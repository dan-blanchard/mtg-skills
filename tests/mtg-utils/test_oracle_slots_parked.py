"""The slots of our own that a parked instruction, amount or condition needs: each by the
card that prints it, by lines phase reads with the slot's words put in, and by the
sentences one word away that stay unread. ``test_oracle_slots`` holds what is true of
every slot."""

import copy
from dataclasses import replace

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
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import ONE_OF_EACH, card_draw_links
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils._analysis.tree_synthesis.types_tribal import (
    has_structural_multicolor_matters,
)
from mtg_utils._card_ir import trees
from mtg_utils._card_ir.oracle import assembly, doc, read_own_words
from mtg_utils._card_ir.oracle.walk import links, places
from mtg_utils._card_ir.trees import corrected_record
from mtg_utils.testkit import test_card, test_phase_records, test_signals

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


# ── what a player did this turn ─────────────────────────────────────────────────

VISITED = "Attractions you've visited this turn"


@pytest.mark.parametrize(
    ("card", "starts", "words", "read"),
    [
        (
            "Storybook Ride",
            "Visit",
            f"Draw cards equal to the number of {VISITED}.",
            True,
        ),
        (
            "Storybook Ride",
            "Visit",
            "Draw a card for each Attraction you visited.",
            False,
        ),
        (
            "Storybook Ride",
            "Visit",
            "Draw a card for each Attraction you've visited.",
            False,
        ),
        (
            "Storybook Ride",
            "Visit",
            "Draw a card for each Attraction you control.",
            True,
        ),
        (
            "Storybook Ride",
            "Visit",
            "Draw a card for each Attraction an opponent has visited this turn.",
            False,
        ),
        (
            "Black Hole",
            "Destroy",
            "Destroy target creature and another target land.",
            True,
        ),
        ("Black Hole", "Destroy", "Destroy target creature and another land.", False),
        (
            "Black Hole",
            "Destroy",
            "Destroy target creature and up to X other target lands.",
            False,
        ),
        ("Black Hole", "Destroy", "Destroy up to X target creatures.", False),
        (
            "Murder",
            "Destroy",
            "Each player who tapped a land this turn sacrifices a land of their choice.",
            False,
        ),
        (
            "Murder",
            "Destroy",
            "Each player who tapped a land for mana sacrifices a land of their choice.",
            False,
        ),
        (
            "Murder",
            "Destroy",
            "Each player who tapped a creature for mana this turn draws a card.",
            False,
        ),
        (
            "Murder",
            "Destroy",
            "Each opponent who tapped a land for mana this turn draws a card.",
            False,
        ),
        (
            "Murder",
            "Destroy",
            "Draw a card unless you turned a permanent face up this turn.",
            True,
        ),
        (
            "Murder",
            "Destroy",
            "Draw a card unless you turned a permanent face down this turn.",
            False,
        ),
        (
            "Murder",
            "Destroy",
            "Draw a card unless a permanent was turned face up this turn.",
            False,
        ),
        (
            "Murder",
            "Destroy",
            "Draw a card unless you turned ~ face up this turn.",
            False,
        ),
        (
            "Murder",
            "Destroy",
            "Draw a card unless a creature died face down this turn.",
            False,
        ),
        ("Murder", "Destroy", "Draw a card unless you pay {2}.", False),
    ],
)
def test_other_words_beside_a_deed_are_not_read(card, starts, words, read):
    assert (_written(_place(card, starts), words) is not None) == read


@pytest.mark.parametrize(
    ("card", "starts"),
    [
        ("Kiora, Master of the Depths", "[+1]"),
        ("Nissa, Genesis Mage", "[+2]"),
        ("Sword of Sinew and Steel", "Whenever equipped"),
        ("Captain's Claws", "Whenever equipped"),
        ("Falconer Adept", "Whenever ~ attacks"),
        ("Evendo Brushrazer", "Whenever you sacrifice"),
        ("Chakra Meditation", "Whenever you cast"),
        ("Shoreline Looter", "Whenever ~ deals"),
        ("Anthropological Mission", "Whenever you cast"),
    ],
)
def test_the_forms_around_a_deed_are_phases_own(card, starts):
    """A second target of one verb, tokens that enter attacking, the top cards exiled, a
    discard with an "unless": as phase writes them where it reads them."""
    place = _place(card, starts)
    assert _written(place, place.words) == _phases(place)


def test_an_unless_behind_two_instructions_under_an_if_is_not_read():
    """Of which of the two it is said the words do not tell."""
    place, asked = (
        _place("Murder", "Destroy"),
        "you've cast a noncreature spell this turn",
    )
    one = f"If you've cast a creature spell this turn, draw a card unless {asked}."
    assert _written(place, one) is not None
    two = one.replace("draw a card", "draw a card and gain 1 life")
    assert _written(place, two) is None


def test_an_unless_of_two_halves_asks_that_neither_is_so():
    """ "Unless A or B" is no discard where A is, or B. The "if you do" in front is
    asked as well."""
    nodes = [*_nodes(corrected_record(_record("Oblivious Bookworm")))]
    [gated] = [n for n in nodes if (n.get("effect") or {}).get("type") == "Discard"]
    did, came, turned = gated["condition"]["conditions"]
    assert did == {"type": "EffectOutcome", "signal": "OptionalEffectPerformed"}
    hidden = {
        **_of("Permanent"),
        "controller": None,
        "properties": [{"type": "FaceDown"}],
    }
    who = {"type": "Controller"}
    entered = {"type": "BattlefieldEntriesThisTurn", "player": who, "filter": hidden}
    up = {"type": "PlayerActionsThisTurn", "player": who, "action": "TurnFaceUp"}
    for half, counts in ((came, entered), (turned, up)):
        assert half["lhs"]["qty"] == counts
        assert (half["comparator"], half["rhs"]["value"]) == ("LT", 1)


def test_desolations_first_sentence_is_read_with_each_player_in_its_place():
    """Its second ("to each player who sacrificed a Plains this way") no rule of ours
    reads: phase writes the damage to each player, as before."""
    place = _place("Desolation", "At the beginning")
    [first, second] = place.words.split(". ", 1)
    who = "each player who tapped a land for mana this turn"
    assert who in first
    said = _written(place, f"{first.replace(who, 'each player')}.")
    assert said["does"]["player_scope"] == {"type": "All"}
    assert _written(place, f"{first}.")["does"]["player_scope"] != {"type": "All"}
    assert _written(place, second) is None


def test_the_first_kill_is_over_at_once():
    """Phase wrote the amount's "this turn" on the kill itself."""
    [spell] = corrected_record(_record("Black Hole"))["abilities"]
    assert spell["duration"] is None
    assert spell["sub_ability"]["multi_target"]["max"]["qty"]["action"] == (
        "VisitAttraction"
    )


@pytest.mark.parametrize(
    ("card", "family"),
    [
        ("Black Hole", "leave"),
        ("Squirrel Squatters", "body"),
        ("Squirrel Squatters", "token body"),
    ],
)
def test_a_count_of_visits_has_its_word_and_no_size(card, family):
    """No file holds how many Attractions a turn visits, and few decks hold one."""
    links = [
        link
        for unit in card_row(test_card(card), LIMITED)["units"]
        for link in unit["links"]
        if link["family"] == family and link.get("why") == how_many.NOBODY_COUNTS
    ]
    assert links
    assert all(link["state"] == "unsized" for link in links)


def test_the_kill_black_hole_always_has_stays_as_it_was():
    """One creature, as Assassinate's: the count of visits adds none it can show."""
    [one] = [
        round(link["value"], 3)
        for unit in card_row(test_card("Black Hole"), LIMITED)["units"]
        for link in unit["links"]
        if link["side"] == "theirs" and link["state"] == "sized"
    ]
    assert 0.6 < one < 0.75


def test_a_player_taps_lands_on_their_own_turn():
    """Desolation at each end step: one land a round of each player, not one a turn."""
    [link] = [
        one
        for one in card_leave_links(test_card("Desolation"))
        if one.verb == "Sacrifice"
    ]
    assert (link.turns, link.active_player, link.types) == ("each", True, ("Land",))
    # out from turn three, it sees some three end steps of an opponent's
    taken = [
        one["value"]
        for unit in card_row(test_card("Desolation"), LIMITED)["units"]
        for one in unit["links"]
        if one["verb"] == "Sacrifice"
    ]
    assert len(taken) == 2
    assert all(2.5 < value < 3.3 for value in taken)


@pytest.mark.parametrize(
    ("said", "deed"),
    [
        ("you've surveilled", "Surveil"),
        ("you've scried", "Scry"),
        ("you turned a permanent face up", "TurnFaceUp"),
        ("you've surveilled twice", None),
        ("an opponent turned a permanent face up", None),
        ("you turned two permanents face up", None),
    ],
)
def test_a_deed_of_this_turn_is_asked_as_phase_asks_it(said, deed):
    """Phase reads Darkblade Agent's "as long as you've surveilled this turn"."""
    [phases] = [
        node
        for node in _nodes(_record("Darkblade Agent"))
        if node.get("type") == "PlayerActionsThisTurn"
    ]
    place = _place("Murder", "Destroy")
    words = f"If {said} this turn, {place.words[0].lower()}{place.words[1:]}"
    asked = _written(place, words)
    if deed is None:
        assert asked is None
        return
    condition = asked["does"]["condition"]
    assert condition["lhs"]["qty"] == {**phases, "action": deed}
    assert (condition["comparator"], condition["rhs"]["value"]) == ("GE", 1)


# ── since your last turn (slots of ours on phase's window of a turn) ─────────────────


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("since your last turn", "SinceYourLastTurnEnded"),
        ("since the end of your last turn", "SinceYourLastTurnEnded"),
        ("since the beginning of your last turn", "SinceYourLastTurnBegan"),
        ("last turn", "LastTurn"),
        ("this turn", None),
        ("since your last upkeep", ""),
        ("since their last turn", ""),
        ("during your last turn", ""),
        ("since your last turn ended", ""),
        ("since the beginning of your last upkeep", ""),
    ],
)
@pytest.mark.parametrize(
    ("card", "starts", "counts"),
    [
        ("Boarded Window", "At the beginning of each end step", "DamageDealtThisTurn"),
        ("Volcanic Torrent", "~ deals X damage", "SpellsCast"),
    ],
)
def test_the_words_of_a_window_and_no_others(card, starts, counts, words, read):
    place = _place(card, starts)
    said = _written(place, place.words.replace("this turn", words))
    if read == "":
        assert said is None
        return
    [qty] = [n for n in _nodes(said) if n.get("type") == counts]
    assert qty.get("window") == read


@pytest.mark.parametrize(
    ("said", "asks"),
    [
        ("you haven't been dealt combat damage", ("You", "CombatOnly", "EQ", 0)),
        ("you weren't dealt damage", ("You", None, "EQ", 0)),
        ("you've been dealt noncombat damage", ("You", "NoncombatOnly", "GE", 1)),
        ("you were dealt 3 or more damage", ("You", None, "GE", 3)),
        ("an opponent was dealt combat damage", ("Opponent", "CombatOnly", "GE", 1)),
        ("a player has been dealt damage", (None, None, "GE", 1)),
        # of one of them, not of all together
        ("an opponent was dealt 3 or more damage", None),
        ("a player was dealt 3 or more damage", None),
        ("you haven't been dealt 3 or more damage", None),
        ("you were dealt 3 or fewer damage", None),
        ("you dealt combat damage", None),
        ("you were dealt excess damage", None),
        ("you were dealt damage by a creature", None),
        ("you were dealt damage twice", None),
    ],
)
def test_who_was_dealt_damage_is_asked_as_phase_asks_it(said, asks):
    place = _place("Boarded Window", "At the beginning of each end step")
    was = "you were dealt 4 or more damage"
    assert was in place.words
    made = _written(place, place.words.replace(was, said))
    if asks is None:
        assert made is None
        return
    whose, kind, comparator, least = asks
    asked = made["asks"]
    qty = asked["lhs"]["qty"]
    who = {"type": "Typed", "controller": whose}
    anyone = {"type": "Player"}
    to = {"type": "And", "filters": [anyone, who]} if whose else anyone
    assert qty["target"] == to
    assert qty.get("damage_kind") == kind
    assert (asked["comparator"], asked["rhs"].get("value", 0)) == (comparator, least)


def _rec_of(card: str) -> dict:
    return corrected_record(_record(card))


def _links_of(card: str, family: str) -> list[dict]:
    row = card_row(test_card(card), LIMITED)
    return [
        link
        for unit in row["units"]
        for link in unit["links"]
        if link["family"] == family
    ]


def test_marchesa_asks_the_turns_since_your_last_one():
    [trig] = [
        t for t in _rec_of("Marchesa, Resolute Monarch")["triggers"] if t["phase"]
    ]
    asked = trig["condition"]
    assert asked["lhs"]["qty"]["window"] == "SinceYourLastTurnEnded"
    assert asked["lhs"]["qty"]["damage_kind"] == "CombatOnly"
    assert (asked["comparator"], asked["rhs"]["value"]) == ("EQ", 0)
    draw = trig["execute"]
    assert draw["effect"]["type"] == "Draw"
    assert draw["sub_ability"]["effect"]["type"] == "LoseLife"


def test_marchesas_card_has_the_word_of_its_condition():
    """No file holds how often you are dealt no combat damage: one card counted, with
    the word every condition nobody counts has, and the life beside it."""
    for family in ("draw", "life"):
        [one] = _links_of("Invasion of Fiora // Marchesa, Resolute Monarch", family)
        assert one["once"] == "a condition"
        assert 0.03 < one["value"] < 0.12


def test_kaboomists_damage_is_one_point_a_use():
    """How many noncreature spells no file holds: ONE, the life family's floor. Its two
    triggers, as it enters and as it is turned up, keep phase's number for the player."""
    trigs = [
        t
        for t in _rec_of("Concert Kaboomist")["triggers"]
        if (t["execute"] or {}).get("effect", {}).get("type") == "DealDamage"
    ]
    assert [t["mode"] for t in trigs] == ["ChangesZone", "TurnFaceUp"]
    for trig in trigs:
        assert trig["execute"]["declares_chosen_group"] == 2**31
        qty = trig["execute"]["effect"]["amount"]["qty"]
        assert qty["filter"]["type_filters"] == [{"Non": "Creature"}]
        assert qty["window"] == "SinceYourLastTurnBegan"
    for link in _links_of("Concert Kaboomist", "life"):
        assert 0.5 < link["value"] < 1


# ── for each color pair, choose a card (two slots of ours on phase's iteration) ──────

REBORN = "Niv-Mizzet Reborn"
A_CARD_A_PAIR = "For each color pair, choose a card that's exactly those colors"
IN_THE_POOL = " from among them"


def _sentence_at(card: str, starts: str, at: int, was: str = "", now: str = ""):
    """Sentence ``at`` of an ability in the place where phase has it, with ``now`` in
    the place of ``was``: the effects our grammar writes, and phase's body."""
    place = _place(card, starts)
    assert was in place.words
    place = replace(place, words=place.words.replace(was, now)) if was else place
    chain = list(links(place.head))
    span = doc.sentences(place.words)[at]
    reads = assembly._reads(place, assembly._context(place, chain, at), span)
    made = None if reads is None else [_said(r.clause.body.effect) for r in reads]
    return made, _said(chain[at]["effect"])


@pytest.mark.parametrize(
    ("card", "starts", "at", "was", "now"),
    [
        (
            "Portent of Calamity",
            "Reveal the top",
            1,
            "For each card type, you may exile a card of that type",
            "For each color pair, you may exile a card that's exactly those colors",
        ),
        (
            "Call the Spirit Dragons",
            "At the beginning",
            0,
            "for each color, put a +1/+1 counter on a Dragon you control of that color",
            (
                "for each color pair, put a +1/+1 counter on a Dragon you control "
                "that's exactly those colors"
            ),
        ),
        (
            "Sanar, Innovative First-Year",
            "At the beginning",
            1,
            "For each of those colors, you may exile a card of that color",
            "For each color pair, you may exile a card that's exactly those colors",
        ),
    ],
)
def test_a_color_pair_in_the_place_of_a_color_changes_the_category_alone(
    card, starts, at, was, now
):
    made, phases = _sentence_at(card, starts, at, was, now)
    assert phases["category"] in ("Color", "CardType")
    assert made == [{**phases, "category": "ColorPair"}]


@pytest.mark.parametrize(
    ("card", "starts", "was", "now"),
    [
        (
            "Portent of Calamity",
            "Reveal the top",
            "you may exile a card of that type",
            "choose a card of that type",
        ),
        (
            "Sanar, Innovative First-Year",
            "At the beginning",
            "For each of those colors, you may exile",
            "For each color, choose",
        ),
    ],
)
def test_a_choice_in_the_place_of_an_exile_changes_the_action_alone(
    card, starts, was, now
):
    """The pool has two sentences that take a card for each kind out of cards shown."""
    made, phases = _sentence_at(card, starts, 1, was, now)
    assert phases["action"]["type"] == "exile_from_pool"
    assert made == [{**phases, "action": {"type": "choose_from_pool"}}]


@pytest.mark.parametrize(
    ("card", "starts", "at"),
    [
        ("Portent of Calamity", "Reveal the top", 1),
        ("Call the Spirit Dragons", "At the beginning", 0),
    ],
)
def test_the_nearest_categories_are_phases_own(card, starts, at):
    made, phases = _sentence_at(card, starts, at)
    assert made == [phases]


def test_the_chosen_and_the_rest_go_where_manifold_insights_puts_them():
    place = _place("Manifold Insights", "Reveal the top")
    chain = list(links(place.head))
    span = doc.sentences(place.words)[2]
    reads = assembly._reads(place, assembly._context(place, chain, 2), span)
    ours = [{"effect": r.clause.body.effect, **r.clause.body.fields()} for r in reads]
    kept = ("effect", "reads_return_result")
    assert _said(ours) == _said([{k: body[k] for k in kept} for body in chain[2:]])


def _reborn(was: str = "", now: str = "") -> list[dict]:
    """The bodies of the card's one trigger as read, with ``now`` in the place of
    ``was`` in the words it prints and in what phase parked of them."""
    rec = copy.deepcopy(_record(REBORN))
    [trig] = rec["triggers"]
    parked = trig["execute"]["sub_ability"]["effect"]
    for held in (trig, parked):
        held["description"] = held["description"].replace(was, now)
    assert not now or now in trig["description"]
    [read] = read_own_words(rec)["triggers"]
    return [*links(read["execute"])]


def test_niv_mizzet_reborn_takes_a_card_of_each_pair():
    shown, choice, taken, left = _reborn()
    assert (shown["effect"]["type"], shown["effect"]["count"]) == ("RevealTop", 10)
    assert choice["effect"]["category"] == "ColorPair"
    assert choice["effect"]["action"] == {"type": "choose_from_pool", "up_to": False}
    number = choice["declares_return_result"]["id"]
    for body, side, to in ((taken, "Chosen", "Hand"), (left, "Unchosen", "Library")):
        assert body["reads_return_result"] == [number, {"side": side}]
        assert body["effect"]["destination"] == to
    assert left["effect"]["library_position"] == {"type": "Bottom"}


@pytest.mark.parametrize(
    ("was", "now", "read"),
    [
        ("For each color pair", "For each color", False),
        (A_CARD_A_PAIR, "For each color, choose a card of that color", True),
        (A_CARD_A_PAIR, "For each card type, choose a card of that type", True),
        (A_CARD_A_PAIR, "For each color pair, choose a card of that color", False),
        (A_CARD_A_PAIR, "For each creature type, choose a card of that type", False),
        ("choose a card", "choose two cards", False),
        ("choose a card", "choose up to one card", False),
        (IN_THE_POOL, " in your graveyard", False),
        # a choice nobody takes the cards of is left as phase has it
        ("into your hand and", "into your graveyard and", False),
        ("the chosen cards into your hand", "the chosen cards onto the battlefield", 0),
        ("and the rest on the bottom", "and the rest on top", False),
    ],
)
def test_other_words_of_a_card_a_pair_are_not_read(was, now, read):
    kinds = [body["effect"]["type"] for body in _reborn(was, now)]
    assert ("ForEachCategory" in kinds) == bool(read)
    assert ("Unimplemented" in kinds) != bool(read)


def test_the_words_of_the_nearest_action_are_read_there():
    """An exile for each color in the choice's place: phase's own instruction."""
    nearest = "For each color, you may exile a card of that color"
    [_shown, choice, *_rest] = _reborn(A_CARD_A_PAIR, nearest)
    assert choice["effect"]["category"] == "Color"
    assert choice["effect"]["action"]["type"] == "exile_from_pool"


def test_a_card_a_pair_has_its_word_and_no_size():
    """Ten cards are seen and at most ten taken: a deck of two colors has one pair, one
    of five has ten. The deck says how many, and no file does."""
    [link] = _links_of(REBORN, "draw")
    assert (link["state"], link["why"]) == ("unsized", ONE_OF_EACH)
    # and it is a card for a deck of many colors, by what it does and not by its words
    [tree] = trees.build_trees("x", test_phase_records(REBORN))
    assert has_structural_multicolor_matters(tree)
    assert "multicolor_matters" in {s.key for s in test_signals(REBORN)}
