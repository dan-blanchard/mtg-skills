"""The rules of the most played cards still open: how many of the milled cards, a player
dealt damage this way, one mode more than once, a keyword's cost that is no mana alone,
an exhaust ability activated again, what a target player does with a card of theirs, a
cost less by mana of a color, and those who did not discard such a card."""

from __future__ import annotations

import copy
import json
from dataclasses import replace

import pytest

from mtg_utils._analysis.links import gates, protection_impact, rare_conditions
from mtg_utils._analysis.links.deaths import card_death_links
from mtg_utils._analysis.links.draw_impact import lost_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, card_per_use
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir import oracle
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import iter_typed_nodes
from mtg_utils._card_ir.mirror.loader import strict_load_card
from mtg_utils._card_ir.oracle.context import ParseContext
from mtg_utils._card_ir.oracle.oracle_cost import less_by_color
from mtg_utils._card_ir.oracle.oracle_dispatch import read_line
from mtg_utils._card_ir.oracle.oracle_effect.zone_change import with_a_card_of_theirs
from mtg_utils._card_ir.oracle.oracle_nom import whole
from mtg_utils._card_ir.oracle.walk import links, places
from mtg_utils._card_ir.trees import _committed_schema, corrected_record, trees_for
from mtg_utils.testkit import test_card, test_phase_records, test_signals


def _bodies(rec: dict) -> list[dict]:
    """Every instruction of ``rec``, in the order it stands in."""
    heads = [*(rec.get("abilities") or ())]
    heads += [t["execute"] for t in rec.get("triggers") or () if t.get("execute")]
    return [body for place in places(rec) for body in links(place.head)] or heads


def _of(rec: dict, effect: str) -> list[dict]:
    return [body for body in _bodies(rec) if body["effect"]["type"] == effect]


def phase_record(card: str, face: str | None = None) -> dict:
    """A face of ``card`` as phase has it: the one of its own name, or ``face``."""
    [rec] = [r for r in test_phase_records(card) if r["name"] == (face or card)]
    return rec


def _read(card: str, face: str | None = None) -> dict:
    """The record as our rules leave it, which every tree of the card is built from."""
    [rec] = [r for r in test_phase_records(card) if r["name"] == (face or card)]
    rec = corrected_record(rec)
    strict_load_card(rec, _committed_schema(), build=False)
    return rec


def _said(words: str) -> list[dict]:
    """The instructions of a spell that says ``words``, or none where one is unread."""
    parked = {"type": "Unimplemented", "name": "x", "description": words}
    body = {"kind": "Spell", "effect": parked, "description": words}
    rest = dict.fromkeys(("cost", "sub_ability", "condition", "duration"))
    rec = {"name": "X", "oracle_text": words, "abilities": [{**rest, **body}]}
    out = _bodies(oracle.read_own_words(rec))
    return [] if any(b["effect"]["type"] == "Unimplemented" for b in out) else out


# ── Of the cards just milled ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("card", "face", "to"),
    [
        ("Thranduil, Sindarin Liege", "Silvan Rally", "Hand"),
        ("Rickety Gazebo", None, "Hand"),
        ("Smuggler's Surprise", None, "Hand"),
        ("Transwarp Hub", None, "Hand"),
        ("The Grand Evolution", None, "Battlefield"),
    ],
)
def test_up_to_two_of_the_milled_are_two(card, face, to):
    """Phase holds "up to" and drops the two; the rest of its node stays."""
    [taken] = [
        b
        for b in _of(_read(card, face), "ChangeZone")
        if b["effect"]["target"]["type"] == "TrackedSetFiltered"
    ]
    assert taken["multi_target"] == {"min": 0, "max": {"type": "Fixed", "value": 2}}
    assert taken["target_choice_timing"] == "Resolution"
    assert taken["effect"]["destination"] == to


# invariant: phase says "any number" and "a" itself, and no rule writes there
@pytest.mark.parametrize("card", ["Rampant Frogantua", "Town Greeter"])
def test_what_phase_says_of_the_milled_stands(card):
    rec = phase_record(card)
    assert _of(_read(card), "ChangeZone") == _of(rec, "ChangeZone")


_MILLED = "Mill four cards, then "


@pytest.mark.parametrize(
    ("words", "many"),
    [
        ("put a land card from among them into your hand.", None),
        (
            "put up to three land cards from among them into your hand.",
            {"min": 0, "max": {"type": "Fixed", "value": 3}},
        ),
        (
            "return any number of creature cards from among them to your hand.",
            {"min": 0, "max": None},
        ),
    ],
)
def test_how_many_of_the_milled_the_words_say(words, many):
    _mill, taken = _said(_MILLED + words)
    assert taken.get("multi_target") == many


@pytest.mark.parametrize(
    "words",
    [
        # no cards were milled
        "Draw four cards, then put up to two land cards from among them into your hand.",
        # another zone, another player, and a bound of our own making
        _MILLED + "put up to two land cards from among them on top of your library.",
        _MILLED + "put up to two land cards from among them into their hand.",
        _MILLED + "put up to two land cards into your hand.",
        _MILLED + "put up to two land cards from among them into your hand tapped.",
    ],
)
def test_other_words_of_the_milled_are_not_read(words):
    assert _said(words) == []


# ── Dealt damage this way ────────────────────────────────────────────────────

_HIT = "~ deals 2 damage to any target and you gain 2 life. "


def test_only_a_player_who_is_hit_discards():
    """ "If a player is dealt damage this way, they discard a card.": the form phase
    writes for the same words of Play with Fire."""
    [discard] = _of(_read("Sonic Shrieker"), "Discard")
    [scry] = _of(_read("Play with Fire"), "Scry")
    assert discard["condition"] == scry["condition"]
    assert discard["effect"]["target"] == {"type": "ParentTarget"}


def test_an_object_hit_is_of_the_kind():
    *_hit, tap = _said(
        "~ deals 2 damage to any target. If a creature is dealt damage this way, you gain 2 life."
    )
    kinds = tap["condition"]["conditions"][-1]
    assert kinds["filter"]["type_filters"] == ["Creature"]
    assert kinds["use_lki"] is False


@pytest.mark.parametrize(
    "words",
    [
        "You gain 2 life. If a player is dealt damage this way, they discard a card.",
        _HIT + "If a player is dealt excess damage this way, they discard a card.",
        _HIT + "Unless a player is dealt damage this way, they discard a card.",
        _HIT + "If a player is dealt damage this turn, they discard a card.",
        # "a player" would be the second target by phase's ``ParentTarget``
        _HIT + "Target player loses 1 life. "
        "If a player is dealt damage this way, they discard a card.",
        _HIT + "Tap target creature. "
        "If a player is dealt damage this way, they discard a card.",
    ],
)
def test_other_words_of_a_hit_are_not_read(words):
    discards = "If a player is dealt damage this way, they discard a card."
    assert _said(_HIT + discards)
    assert _said(_HIT + "Each opponent loses 1 life. " + discards)
    assert _said(words) == []


# ── One mode more than once ──────────────────────────────────────────────────


def _modal(rec: dict) -> tuple[int, int, int]:
    modal = rec["modal"]
    return modal["min_choices"], modal["max_choices"], modal["mode_count"]


def test_four_of_two_modes_are_four():
    assert _modal(phase_record("Moment of Reckoning")) == (0, 2, 2)
    assert _modal(_read("Moment of Reckoning")) == (0, 4, 2)


# invariant: as many as there are modes, or fewer, and phase is right
@pytest.mark.parametrize("card", ["Mystic Confluence", "Rootcast Apprenticeship"])
def test_a_choice_phase_has_right_stands(card):
    assert _modal(_read(card)) == _modal(phase_record(card))
    rec = phase_record(card)
    assert oracle.read_own_words(rec) is rec  # no rule says it did anything


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("Choose up to four", "Choose up to X"),
        ("Choose up to four", "Choose up to four {P} worth of modes"),
        ("Choose up to four", "An opponent chooses up to four"),
        ("more than once.", "more than once. If you do, choose up to five instead."),
        (
            "You may choose the same mode more than once.",
            "If this spell was kicked, choose up to five instead.",
        ),
    ],
)
def test_other_words_of_a_choice_are_not_read(was, now):
    rec = copy.deepcopy(phase_record("Moment of Reckoning"))
    assert _modal(oracle.read_own_words(rec)) == (0, 4, 2)
    rec["oracle_text"] = rec["oracle_text"].replace(was, now)
    assert _modal(oracle.read_own_words(rec)) == (0, 2, 2)


def test_a_mode_that_may_not_come_again_is_capped():
    rec = copy.deepcopy(phase_record("Moment of Reckoning"))
    rec["modal"]["allow_repeat_modes"] = False
    assert _modal(oracle.read_own_words(rec)) == (0, 2, 2)


# ── A keyword's cost that is no mana alone ───────────────────────────────────


def _keyword(rec: dict, name: str) -> dict:
    [held] = [k[name] for k in rec["keywords"] if isinstance(k, dict) and name in k]
    return held


def test_ward_by_a_choice_and_by_a_deed():
    choice = _keyword(_read("Titania, Rugged Rumbler"), "Ward")
    assert [c["type"] for c in choice["data"]["costs"]] == ["Discard", "Mana"]
    assert choice["data"]["type"] == "OneOf"
    deed = _keyword(_read("Axebane Ferox"), "Ward")
    assert deed["data"] == {"type": "CollectEvidence", "amount": 4}


def test_warp_for_mana_and_life():
    paid = _keyword(_read("Timeline Culler"), "Warp")["data"]
    assert [c["type"] for c in paid["costs"]] == ["Mana", "PayLife"]
    assert paid["costs"][1]["amount"] == {"type": "Fixed", "value": 2}


@pytest.mark.parametrize(
    ("card", "keyword", "line"),
    [
        ("Acorn Harvest", "Flashback", "{1}{G}, Pay 3 life"),
        ("Detective's Phoenix", "Bestow", "{R}, Collect evidence 6"),
    ],
)
def test_the_cost_is_what_phase_writes_of_another_keyword(card, keyword, line):
    """The words of a cost phase reads behind a keyword that has the place for it."""
    [(_list, made)] = read_line(f"Warp—{line}.") or [("", {})]
    assert made["Warp"] == _keyword(phase_record(card), keyword)


@pytest.mark.parametrize(
    "line",
    [
        "Ward—Pay 2 life.",  # phase's own value
        "Ward—{2}, Pay 2 life.",  # and its compound
        "Warp—{B}.",
        "Ward—Discard a card and pay {2}.",
        "Ward—Discard a card at random or pay {2}.",
        "Ward—Discard a card or pay {2} for each card in your hand.",
        "Recover—{B}, Pay 2 life.",
    ],
)
def test_other_costs_behind_a_dash_are_not_read(line):
    assert read_line("Ward—Discard a card or pay {2}.") is not None
    assert read_line(line) is None


# ── An exhaust ability again ─────────────────────────────────────────────────

_AGAIN = "you may activate exhaust abilities as though they haven't been activated."
ONCE = "As long as you haven't activated an exhaust ability this turn, "


def test_exhaust_abilities_are_activated_again_once_a_turn():
    [static] = _read("Elvish Refueler")["static_abilities"]
    tag = {"type": "Exhaust"}
    assert static["mode"] == {"ActivateAsThoughUnactivated": {"tag": tag}}
    yours, unused = static["condition"]["conditions"]
    assert yours == {"type": "DuringYourTurn"}
    assert unused["lhs"]["qty"] == {
        "type": "AbilitiesActivatedThisTurn",
        "player": {"type": "Controller"},
        "tag": tag,
    }
    assert (unused["comparator"], unused["rhs"]["value"]) == ("EQ", 0)


@pytest.mark.parametrize(
    "line",
    [
        "As long as you haven't activated an exhaust ability this game, " + _AGAIN,
        "As long as you haven't activated a loyalty ability this turn, " + _AGAIN,
        ONCE.replace("As", "During each opponent's turn, as") + _AGAIN,
        ONCE + "you may activate exhaust abilities as though they had haste.",
        ONCE
        + "you may activate exhaust abilities as though those creatures had haste.",
        ONCE + "you may activate abilities of creatures you control as though they "
        "haven't been activated.",
    ],
)
def test_other_words_of_exhaust_are_not_read(line):
    assert read_line(ONCE + _AGAIN) is not None
    assert read_line(line) is None


def test_the_condition_beside_it_is_phases_own():
    """The phrase exchanged for a deed phase has: the rest of the line is the same."""
    asks = "As long as you attacked this turn, "
    [(_list, ours)], [(_list, theirs)] = (
        read_line(ONCE + _AGAIN),
        read_line(asks + _AGAIN),
    )
    assert theirs["condition"]["lhs"]["qty"]["type"] == "AttackedThisTurn"
    assert {**ours, "condition": None} == {**theirs, "condition": None}


@pytest.mark.parametrize("card", ["Tyvar, Jubilant Brawler", "Thousand-Year Elixir"])
def test_the_same_frame_with_haste_is_phases_own_node(card):
    """ "You may activate abilities of creatures you control as though those creatures
    had haste.": phase reads it, and so do we."""
    [theirs] = [
        static
        for static in phase_record(card)["static_abilities"]
        if static["mode"] == "CanActivateAbilitiesAsThoughHaste"
    ]
    [(_list, ours)] = read_line(theirs["description"]) or [("", {})]
    assert ours["affected"] == theirs["affected"]
    assert (ours["mode"], ours["condition"]) == (theirs["mode"], theirs["condition"])


# ── What a target player does with a card of theirs ──────────────────────────


def _trigger_of(card: str, words: str) -> dict:
    """The trigger of ``card`` with ``words`` in the place of its instructions."""
    rec = copy.deepcopy(phase_record(card))
    [trig] = rec["triggers"]
    was = trig["execute"]["effect"]["description"]
    rec = json.loads(json.dumps(rec).replace(json.dumps(was)[1:-1], words))
    return oracle.read_own_words(rec)["triggers"][0]


def test_a_target_opponent_may_put_a_creature():
    """As phase has it of Kyoki ("target opponent exiles a card from their hand"), with
    the "may" as it has it of Bane."""
    [trig] = _read("Wumpus Aberration")["triggers"]
    was_spent = {"type": "ManaSpentCondition", "text": "{C} was spent to cast it"}
    assert trig["condition"] == {"type": "Not", "condition": was_spent}
    [drowner] = _read("Drowner of Truth")["triggers"]
    assert drowner["condition"] == was_spent
    who, puts = links(trig["execute"])
    group = {"type": "DeclaredPlayer", "group": who["declares_chosen_group"]}
    assert (puts["optional"], puts["optional_player"]) == (True, group)
    assert puts["effect"]["destination"] == "Battlefield"
    assert puts["effect"]["target"]["type_filters"] == ["Creature"]


@pytest.mark.parametrize("card", ["Kyoki, Sanity's Eclipse", "Karn Liberated"])
def test_a_target_player_exiles_a_card_as_phase_has_it(card):
    rec = phase_record(card)
    head = rec["triggers"][0]["execute"] if rec["triggers"] else rec["abilities"][0]
    theirs = [*links(head)][:2]
    words = head["description"] or rec["triggers"][0]["description"]
    said = words[words.lower().index("target ") :].split(".")[0]
    ours = whole(with_a_card_of_theirs(ParseContext()), said[0].lower() + said[1:])
    assert ours.effect["target"]["type"] == theirs[0]["effect"]["target"]["type"]
    moved, held = ours.also.effect, theirs[1]["effect"]
    for part in ("actor", "origin", "destination", "target"):
        assert _slim(moved[part]) == _slim(held[part])


def _slim(node: object) -> object:
    """``node`` without what stands at rest."""
    if isinstance(node, dict):
        return {k: _slim(v) for k, v in node.items() if v not in (None, [])}
    return [_slim(v) for v in node] if isinstance(node, list) else node


@pytest.mark.parametrize(
    "words",
    [
        "target opponent may put two creature cards from their hand onto the battlefield",
        "target opponent may put a creature card from your hand onto the battlefield",
        "target opponent may put a creature card from their library onto the battlefield",
        "each opponent may puts a creature card from their hand onto the battlefield",
    ],
)
def test_other_words_of_a_card_of_theirs_are_not_read(words):
    trig = _trigger_of("Wumpus Aberration", words)
    assert trig["execute"]["effect"]["type"] == "Unimplemented"


# ── A cost less by mana of a color ───────────────────────────────────────────


@pytest.mark.parametrize(
    ("card", "generic", "color", "asks"),
    [
        ("Kami of Jealous Thirst", 4, "Black", ("CardsDrawnThisTurn", 3)),
        ("Flying Drone", 1, "Blue", ("BattlefieldEntriesThisTurn", 1)),
    ],
)
def test_an_ability_costs_less_by_a_color(card, generic, color, asks):
    [ability] = _read(card)["abilities"]
    less = ability["cost_reduction"]
    assert (less["amount_per"], less["shards_per"]) == (generic, [color])
    asked = less["condition"]
    assert (asked["lhs"]["qty"]["type"], asked["rhs"]["value"]) == asks
    assert all(b["effect"]["type"] != "Unimplemented" for b in links(ability))


def test_the_condition_of_a_cost_is_as_phase_writes_it():
    """Phase's own "This ability costs {2} less to activate if you control a legendary
    creature.", with a color put in for us to read."""
    [ability] = phase_record("Esquire of the King")["abilities"]
    held = ability["cost_reduction"]
    line = ability["description"].split(". ")[-1].replace("{2}", "{2}{W}")
    ours = whole(less_by_color(ParseContext()), line)
    assert ours["shards_per"] == ["White"]
    assert ours["amount_per"] == held["amount_per"]
    assert ours["condition"]["comparator"] == held["condition"]["comparator"]
    assert ours["condition"]["type"] == held["condition"]["type"]


@pytest.mark.parametrize(
    "line",
    [
        "This ability costs {4} less to activate if you've drawn three cards this turn.",
        "This ability costs {4}{B} more to activate if you've drawn a card this turn.",
        "This spell costs {4}{B} less to cast if you've drawn a card this turn.",
        "This ability costs {4}{B} less to activate for each card in your hand.",
        # a form phase has of a static ability alone
        "This ability costs {4}{B} less to activate if ~ is tapped.",
    ],
)
def test_other_words_of_a_cost_are_not_read(line):
    fits = (
        "This ability costs {4}{B} less to activate if you've drawn a card this turn."
    )
    assert whole(less_by_color(ParseContext()), fits) is not None
    assert whole(less_by_color(ParseContext()), line) is None


# ── Those of them who did not discard such a card ────────────────────────────


def test_a_card_for_each_target_who_kept_such_a_card():
    [trig] = _read("Hollow Marauder")["triggers"]
    discards, draws = links(trig["execute"])
    group = discards["declares_chosen_group"]
    assert draws["player_scope"] == {"type": "DeclaredPlayers", "group": group}
    assert draws["effect"]["target"] == {"type": "OriginalController"}
    asked = draws["condition"]["condition"]["filter"]
    assert draws["condition"]["type"] == "Not"
    assert (asked["type"], asked["caused_by"]) == ("TrackedSetPossessor", "Discarded")
    [size] = asked["filter"]["properties"]
    assert (size["comparator"], size["value"]["value"]) == ("GE", 4)


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("For each of those opponents who", "For each opponent who"),
        ("who didn't discard", "who discarded"),
        ("didn't discard", "didn't sacrifice"),  # nobody was told to
        ("draw a card", "that player loses 3 life"),
        ("any number of target opponents each discard", "each opponent discards"),
    ],
)
def test_other_words_of_who_kept_are_not_read(was, now):
    rec = json.loads(json.dumps(phase_record("Hollow Marauder")).replace(was, now))
    if was.startswith("any number"):  # no player is chosen, so nobody is "those"
        rec["triggers"][0]["execute"].pop("declares_chosen_group")
    [trig] = oracle.read_own_words(rec)["triggers"]
    assert [*links(trig["execute"])][-1]["effect"]["type"] == "Unimplemented"


def test_those_who_did_not_sacrifice_are_asked_what_they_controlled():
    """The other deed phase tells apart (``caused_by``)."""
    rec = json.loads(
        json.dumps(phase_record("Hollow Marauder"))
        .replace("discard a card with mana value 4 or greater", "sacrifice a creature")
        .replace("each discard a card", "each sacrifice a creature")
    )
    head = rec["triggers"][0]["execute"]
    head["effect"] = {
        "type": "Sacrifice",
        "target": head["effect"]["target"],
        "count": {"type": "Fixed", "value": 1},
    }
    [trig] = oracle.read_own_words(rec)["triggers"]
    asked = [*links(trig["execute"])][-1]["condition"]["condition"]["filter"]
    assert (asked["possession"], asked["caused_by"]) == ("Controller", "Sacrificed")
    assert asked["filter"]["type_filters"] == ["Creature"]


@pytest.mark.parametrize("keyword", ["boast", "power-up"])
def test_abilities_of_another_keyword(keyword):
    [(_list, made)] = read_line(ONCE + _AGAIN.replace("exhaust", keyword))
    tag = made["mode"]["ActivateAsThoughUnactivated"]["tag"]["type"]
    assert tag == {"boast": "Boast", "power-up": "PowerUp"}[keyword]


# ── What reads the new forms ─────────────────────────────────────────────────


def test_a_creature_a_chosen_opponent_puts_is_theirs():
    """CR 110.2a: it enters under the control of the player told to put it there."""
    keys = {signal.key for signal in test_signals("Wumpus Aberration")}
    assert not keys & {"cheat_into_play", "permanent_etb"}
    # the same put told to each player is yours too, as before
    assert "cheat_into_play" in {s.key for s in test_signals("Show and Tell")}


def _cards(name: str, part: str, board: str = "limited") -> float:
    return sum(
        figure.value
        for one in card_readout(test_card(name), BOARDS[board]).families
        for figure in one.figures
        if one.family == "card draw" and figure.part == part
    )


def test_the_damage_that_kills_a_creature_hits_no_player():
    """One target (CR 115.4). By hand: 2 damage finds a creature it kills on .6 to .8 of
    its uses, so .2 to .4 of them are left for a player; .82 uses a copy, a card in the
    hand on .95 of the turns: .16 to .31 cards, where the general chance said .55."""
    assert 0.16 <= _cards("Sonic Shrieker", "theirs: cards lost") <= 0.31
    # the scry of the same condition, .19 cards where every cast has it: a spell is held
    # for a creature it kills, .7 to .85 of its casts, so .15 to .3 are left
    assert 0.028 <= _cards("Play with Fire", "yours") <= 0.057


@pytest.mark.parametrize("board", BOARDS)
@pytest.mark.parametrize("name", ["Sonic Shrieker", "Play with Fire"])
def test_what_is_left_is_what_its_own_removal_leaves(name, board):
    card = test_card(name)
    (kill,) = card_death_links(card)
    link = next(iter([*lost_links(card), *card_draw_links(card)]))
    takes = card_per_use(card, kill, BOARDS[board], "theirs")
    assert gates.share(link, card, BOARDS[board]) == pytest.approx(1 - takes)


def test_other_conditions_on_the_damage_are_not_a_player_hit():
    """Each one part away from "if a player is dealt damage this way"."""
    [cond] = [
        node.condition
        for unit in trees_for(test_card("Play with Fire"))[0].units
        for node in iter_typed_nodes(unit.node)
        if tag_of(getattr(node, "condition", None)) == "And"
    ]
    some, spared = cond.conditions
    what = spared.condition
    creature = replace(what.filter, type_filters=["Creature"])
    yours = replace(what.filter, controller="You")

    def asks(*parts: object):
        return rare_conditions.asks(replace(cond, conditions=[*parts]))

    assert asks(some, spared) == asks(spared, some)
    assert asks(some, spared) == (rare_conditions.PLAYER_HIT, 1, False)
    for near in (
        (some, what),  # a permanent was hit
        (some, replace(spared, condition=replace(what, filter=creature))),
        (some, replace(spared, condition=replace(what, filter=yours))),
        (replace(some, comparator="GE"), spared),
        (replace(some, rhs=replace(some.rhs, value=1)), spared),
        (some, spared, spared),
        (spared,),
    ):
        assert asks(*near) is None


def test_a_ward_in_one_of_two_ways_is_unsized():
    """The row for a ward paid otherwise would read ward {3}; {2} always pays this."""
    words = [str(n) for n in _not_read("Titania, Rugged Rumbler")]
    assert any(protection_impact.WARD_EITHER in word for word in words)
    assert not _not_read("Axebane Ferox")


def test_the_permission_is_named_as_unread_where_no_log_counts_its_uses():
    """On limited the card's own exhaust uses hold the second ones."""
    [word] = [str(n) for n in _not_read("Elvish Refueler", "brawl")]
    assert "ActivateAsThoughUnactivated" in word


def _not_read(card: str, board: str = "limited") -> list:
    return list(card_readout(test_card(card), BOARDS[board]).not_read)
