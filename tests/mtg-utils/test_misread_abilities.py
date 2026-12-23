"""Abilities phase, or a link, read wrongly without a word (ADR-0070's amendment "read
wrongly without a word"): the rows of ``data/misread_abilities.json``, the card's own
"~" that leaves nothing, the second cast's "if cast from a graveyard", tokens made
instead of tokens, a payment another player is asked, a discard only a player can make."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.ability_classes import classify
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.families import FAMILIES, SECOND_CAST, card_row
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, Board
from mtg_utils._analysis.links.opened import open_lines
from mtg_utils._analysis.links.tap_impact import STUN_ON_TAPPED, permanents_tapped
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir import reworded_clauses as rc
from mtg_utils._card_ir.trees import _committed_schema, corrected_record, drifted_faces
from mtg_utils._phase import PHASE_TAG
from mtg_utils.testkit import test_card, test_card_ir, test_phase_records


def _figures(name: str, board: Board, family: str) -> dict[str, float]:
    test_card_ir(name)  # the trees, from the snapshot's own records
    out: dict[str, float] = {}
    for fam in card_readout(test_card(name), board).families:
        for fig in fam.figures:
            if fam.family == family:
                out[fig.part] = out.get(fig.part, 0) + fig.value
    return out


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "count"),
    [
        ("Abyssal Harvester", 1),
        ("Anafenza, Unyielding Lineage", 1),
        ("Arc Spitter", 1),
        ("Ares, God of War", 1),
        ("Osteomancer Adept", 1),
        ("Bane of Bala Ged", 1),
        ("Bitter Work", 1),
        ("Bounding Felidar", 1),
        ("Case of the Crimson Pulse", 1),
        ("Case of the Gateway Express", 1),
        ("Case of the Locked Hothouse", 1),
        ("Case of the Ransacked Lab", 1),
        ("Crashing Wave", 1),
        ("Critical Hit", 1),
        ("Cut Short", 1),
        ("Dark Salvation", 1),
        ("Desert Were-Worm", 1),
        ("Dreadmaw's Ire", 1),
        ("Flourishing Bloom-Kin", 1),
        ("Goblin Maskmaker", 1),
        ("Gríma Wormtongue", 1),
        ("Hide in Plain Sight", 1),
        ("Hollow Marauder", 1),
        ("Interface Ace", 1),
        ("Invasion of Pyrulea", 1),
        ("Invasion of Regatha", 1),
        ("Lethal Throwdown", 1),
        ("Meathook Massacre II", 2),
        ("Merry, Esquire of Rohan", 1),
        ("Night Nurse, Healer of Heroes", 1),
        ("Phelia, Exuberant Shepherd", 1),
        ("Radiant Strike", 1),
        ("Runescale Stormbrood // Chilling Screech", 1),
        ("Sonar Strike", 1),
        ("Soul of Emancipation", 1),
        ("Specter of Mortality", 1),
        ("Starving Revenant", 1),
        ("Tasigur, the Golden Fang", 1),
        ("Thunder of Unity", 1),
        ("Wild Slash", 1),
    ],
)
def test_misread_canary(name, count):
    """phase still reads the ability as the row holds it; its place is taken whole."""
    recs = test_phase_records(name)
    held = [
        row
        for rec in recs
        for field in rc.FIELDS
        for ability in rec.get(field) or ()
        if (row := rc.reworded_row(field, ability, (rec["name"],))) in rc.misread_rows()
    ]
    assert len(held) == count, (
        f"misread_abilities {name}: RETIRE-READY or CHANGED. phase reads the ability "
        "otherwise: delete its entry from say.json, or make the table again."
    )
    for row in held:
        assert not list(rc.parked_clauses(row["typed"]))
        assert rc.reading(next(iter(row["typed"].values()))[0]) != row["read"]
    assert not drifted_faces([corrected_record(r) for r in recs], _committed_schema())


def test_the_table_is_the_pinned_parsers():
    raw = files("mtg_utils").joinpath("data/misread_abilities.json").read_bytes()
    digest = "5a76de7b194a8bf46d20cfa5368ebd640657fe4ffe4040678dea3872b4a1d520"
    assert hashlib.sha256(raw).hexdigest() == digest == rc.MISREAD_SHA256
    assert json.loads(raw)["phase"] == PHASE_TAG
    assert len(json.loads(raw)["rows"]) == 42


def test_another_reading_finds_no_row():
    """The key is phase's whole reading, not the words alone."""
    trigger = next(
        t
        for rec in test_phase_records("Phelia, Exuberant Shepherd")
        for t in rec["triggers"]
    )
    assert rc.reworded_row("triggers", trigger, ()) is not None
    assert rc.reworded_row("triggers", {**trigger, "optional": True}, ()) is None


def test_the_open_lines_are_the_pinned_parsers():
    raw = files("mtg_utils").joinpath("data/open_lines.json").read_bytes()
    digest = "89688a4345300036caf7b2f41e6922f1ee135821b80f240633528b5c3b7ed7bc"
    assert hashlib.sha256(raw).hexdigest() == digest == rc.OPEN_SHA256
    assert json.loads(raw)["phase"] == PHASE_TAG
    assert len(json.loads(raw)["rows"]) == 96


@pytest.mark.retirement_canary
def test_another_reading_leaves_no_line_open():
    """An open line is keyed on phase's whole reading: once the parse changes,
    the word finds no line."""
    trigger = next(
        t
        for rec in test_phase_records("Emrakul, the Promised End")
        for t in rec["triggers"]
        if rc.reading(t) in rc.open_words()
    )
    assert rc.open_words()[rc.reading(trigger)] == "the opponent's extra turn"
    assert rc.reading({**trigger, "optional": True}) not in rc.open_words()


_X_SPELL = "only a spell with {X} in its cost"
_SAME_NAME = "only a spell with the same name as a card exiled with it"


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Frontline Medic", _X_SPELL),
        ("Mindreaver", _SAME_NAME),
        ("Grimoire Thief", _SAME_NAME),
    ],
)
def test_a_counter_whose_narrowing_phase_drops_stays_open(name, word):
    """phase's target is any spell: the row holds until it types the narrowing."""
    held = [
        rc.open_words().get(rc.reading(a))
        for rec in test_phase_records(name)
        for a in rec["abilities"]
    ]
    assert word in held, f"{name}: phase reads the counter otherwise: retire the row."
    assert not _figures(name, LIMITED, "counterspells")
    assert any(_figures("Essence Scatter", LIMITED, "counterspells").values())


@pytest.mark.parametrize(
    ("name", "board", "family", "part", "low", "high"),
    [
        # 0.774 counters at every attack, times the one condition value 0.7
        ("Phelia, Exuberant Shepherd", LIMITED, "boosts", "yours", 1.7, 2.2),
        ("Phelia, Exuberant Shepherd", BRAWL, "boosts", "yours", 1.6, 2.1),
        # the attacks while saddled, one life for each creature that got a counter
        ("Bounding Felidar", LIMITED, "life", "yours", 0.5, 0.8),
        ("Bounding Felidar", BRAWL, "life", "yours", 0.4, 0.7),
        # one card beside the 3 life already charged
        ("Starving Revenant", LIMITED, "card draw", "yours", 1.0, 1.3),
        # 0.652 times 0.7: nothing is drawn where the card discarded costs 4 or more
        ("Hollow Marauder", LIMITED, "card draw", "yours", 0.4, 0.5),
        ("Dark Salvation", LIMITED, "tokens", "yours", 1.6, 2.0),  # X: G592
        ("Tasigur, the Golden Fang", LIMITED, "card draw", "yours", 0.1, 0.3),
        # "If a player is dealt damage this way": 0.693 arrivals times 0.7
        ("Sonic Shrieker", LIMITED, "card draw", "theirs: cards lost", 0.42, 0.55),
        ("Sonic Shrieker", BRAWL, "card draw", "theirs: cards lost", 0.29, 0.39),
    ],
)
def test_the_mended_figures(name, board, family, part, low, high):
    assert low < _figures(name, board, family)[part] < high


@pytest.mark.parametrize(
    "name",
    [
        "Patched Plaything",  # enters with -1/-1 counters: its size, not its death
        "Vren, the Relentless",  # "exile it instead": the creature that would die
        "Loathsome Troll",  # "only if this card is in your graveyard"
    ],
)
def test_the_card_itself_leaves_nothing(name):
    assert not _figures(name, LIMITED, "removal").get("yours")


def test_the_counters_it_enters_with_are_read_by_its_body():
    test_card_ir("Patched Plaything")
    assert card_body(test_card("Patched Plaything")).read_units == (0,)


def test_a_creature_that_exiles_itself_still_leaves():
    # invariant: the drop asks for a replacement or the graveyard, not for "~"
    assert _figures("Kalitas, Traitor of Ghet", LIMITED, "removal")["yours: paid"] > 0


def test_tokens_instead_of_tokens_are_no_new_ones():
    assert not _figures("Jinnie Fay, Jetmir's Second", LIMITED, "tokens")
    assert not _figures("Divine Visitation", BRAWL, "tokens")


@pytest.mark.parametrize("name", ["Jinnie Fay, Jetmir's Second", "Divine Visitation"])
def test_every_family_reads_a_card_of_tokens_instead_of_tokens(name):
    """The life number and the coverage rows line their units up by the token walk."""
    test_card_ir(name)
    row = card_row(test_card(name), LIMITED)
    assert not row["errors"]


def test_the_payment_another_player_is_asked():
    """The enchanted creature's controller pays 2 life each upkeep or loses it, and that
    player chooses: the exile is no sure kill. It read a plain kill's .76 until the
    read-through's judges called that too high (2026-12-22): the line is OPEN, no
    creature removed and no life read, until the payments are counted. The exile is
    still in the tree, marked as one its payer can avoid: no figure is not no link."""
    card = test_card("Morgul-Knife Wound")
    exile = [link for link in card_leave_links(card, 0) if link.route == "move"]
    assert [link.avoidable for link in exile] == [True]
    assert [(o.word, o.stands) for o in open_lines(card).values()] == [
        ("payable exile read as sure", ("boost",))
    ]
    assert not any(_figures("Morgul-Knife Wound", LIMITED, "removal").values())
    assert not any(_figures("Morgul-Knife Wound", LIMITED, "life").values())


def test_the_mana_of_a_second_draw_makers_tokens_stays_open():
    """Emrakul's Messenger makes an Eldrazi Spawn on your second draw of a turn. Its
    tokens and their bodies read at the counted share of turns that have one (slice
    token-count-once: .39 tokens a copy seen on limited); the mana link of the same
    trigger still counts one sure firing (.87 mana made), more than the tokens there
    are to sacrifice. So the line stays OPEN for the mana alone, and the card does not
    count as read, until the mana link carries the event's counted share."""
    card = test_card("Emrakul's Messenger")
    assert [(o.word, o.stands) for o in open_lines(card).values()] == [
        ("the mana of tokens made on an Nth event of a turn", ("body", "token body"))
    ]
    tokens = sum(_figures("Emrakul's Messenger", LIMITED, "tokens").values())
    assert 0.35 < tokens < 0.42
    assert not any(_figures("Emrakul's Messenger", LIMITED, "mana").values())


@pytest.mark.parametrize(
    "name",
    [
        "Summoner's Sending",
        "Uchuulon",
        "Currency Converter",
        "Fisher's Talent",
        "Churning Reservoir",
    ],
)
def test_a_maker_under_a_condition_the_link_drops_gives_no_tokens(name):
    """ "If you do", "if you revealed it", "activate only if": the link carries none of
    them and the maker repeated as if free, so the line is OPEN for its tokens and
    their bodies alone, every other family standing."""
    card = test_card(name)
    (line,) = open_lines(card).values()
    assert line.word == "tokens made under a condition the link does not carry"
    assert set(line.stands) == {f.name for f in FAMILIES} - {"body", "token body"} | {
        SECOND_CAST
    }
    for board in (LIMITED, BRAWL):
        assert not any(_figures(name, board, "tokens").values())
        assert not any(_figures(name, board, "creature tokens' bodies").values())


@pytest.mark.parametrize(
    ("name", "part", "least"),
    [
        ("Ruthless Negotiation", "card draw: yours", 0.5),  # "draw a card"
        ("Nibelheim Aflame", "card draw: yours", 0.8),  # hand gone, four cards
        ("Increasing Devotion", "tokens: yours", 3.5),  # "ten of those instead"
        ("Plunder the Trollshaws", "card draw: yours", 1.0),  # two cards for one
    ],
)
def test_the_second_cast_is_from_the_graveyard(name, part, least):
    got = _figures(name, LIMITED, "second cast")
    assert got[f"second cast (flashback): {part}"] > least


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Doom Reigns Supreme", "waits for the Nth counter"),
        ("Shiko, Paragon of the Way", "a copy cast for free"),
        ("Nahiri's Wrath", "X cards discarded, damage by their mana value"),
        ("Tamiyo, Field Researcher", "an emblem"),
        ("Consign // Oblivion", "the second half's discard"),
        (
            "Unstable Glyphbridge // Sandswirl Wanderglyph",
            "spares one small creature a side",
        ),
        ("Mikey & Don, Party Planners", "a counter on what is cast from the top"),
        ("Emrakul, the Promised End", "the opponent's extra turn"),
        ("Aetherflux Reservoir", "a payment of life it may not have"),
    ],
)
def test_a_line_read_wrongly_is_left_open_with_its_word(name, word):
    test_card_ir(name)
    assert word in {a.sub for a in classify(card_row(test_card(name), LIMITED))}


def test_a_payoff_at_the_nth_counter_has_no_number():
    assert not _figures("Doom Reigns Supreme", LIMITED, "card draw")


def test_a_chapter_is_no_nth_counter():
    test_card_ir("History of Benalia")
    row = card_row(test_card("History of Benalia"), LIMITED)
    assert "waits for the Nth counter" not in {a.sub for a in classify(row)}


def test_the_dying_creatures_controller_pays():
    life = _figures("Meathook Massacre II", LIMITED, "life")
    assert life["theirs"]
    assert "everyone" not in life


def test_a_second_cast_keeps_the_plain_line():
    second = _figures("From Father to Son", LIMITED, "second cast")
    # it read 0.595; row SL.1 asks a Vehicle card (0.0434 of the average deck) of
    # the 24 left at the flashback's turn: 0.595 x 0.655 = 0.390
    assert 0.38 < second["second cast (flashback): card draw: yours"] < 0.41


def test_stun_counters_on_a_tapped_creature_have_their_word():
    test_card_ir("Crashing Wave")
    words = permanents_tapped(test_card("Crashing Wave"), LIMITED).words
    left = permanents_tapped(test_card("Crashing Wave"), LIMITED)
    assert STUN_ON_TAPPED in str(left) or STUN_ON_TAPPED in words


def test_the_back_face_ends_after_the_second_cast_alone():
    test_card_ir("Esper Origins // Summon: Esper Maduin")
    card = test_card("Esper Origins // Summon: Esper Maduin")
    figs = {
        (f.family, x.part): x.value
        for f in card_readout(card, LIMITED).families
        for x in f.figures
    }
    assert not figs.get(("removal", "yours"))
    assert any(f == "second cast" for f, _ in figs)


# invariant: an own replacement that exiles the card itself takes it off the battlefield
def test_an_own_replacement_is_no_second_loss():
    """ "If Progenitus would be put into a graveyard from anywhere, ... shuffle it into
    its owner's library instead": the death never happens (CR 614.6)."""
    links = card_leave_links(test_card("Progenitus"), None)
    assert not any(lk.whose == "self" for lk in links)
