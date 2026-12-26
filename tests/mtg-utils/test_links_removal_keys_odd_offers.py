"""The removal keys' part two: its odd offers fixed at their cause (ADR-0070's
amendment "the removal keys' part two: its odd offers fixed at their cause";
the owner's rulings of 2026-12-14). Real cards only (``mtg_utils.testkit``);
each mover's number through the public entry (``impact``) on the three real
boards, inside a two-sided range narrower than its move, around a value worked
by hand in the comment from the card's oracle text and the number's own pieces
(``uses_by_turn`` and ``per_use``, printed by
``~/mtg/tuner-work/cause-graph/impact/removal-keys-2-fixes/hand.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.labels import card_key_view_links, removes_for_a_row
from mtg_utils._analysis.roles import removals_a_game
from mtg_utils.testkit import test_card, test_signals

#: The half-width of the range around a hand value, well inside every move.
WITHIN = 0.002


def _id(value: object) -> str:
    """A parametrized case's id: a board by its name, anything else as is."""
    return getattr(value, "name", None) or str(value)


def _keys(name: str) -> set[str]:
    return {s.key for s in test_signals(name)}


# ── 1. A granted activated ability on its holder itself ────────────────────────


def _granted(name: str) -> list[tuple[str, bool, str]]:
    """Each leave link an ability the card hands out makes: its route, whether
    it targets, and whose."""
    return [
        (link.route, link.targeted, link.whose)
        for link in card_leave_links(test_card(name))
        if link.delivery == "granted:activated"
    ]


def test_a_granted_activated_ability_on_its_holder_is_its_controllers_own():
    # Hibernation Sliver: 'All Slivers have "Pay 2 life: Return this permanent
    # to its owner's hand."' Only a Sliver's controller can activate it (CR
    # 602.2), so an opponent's Sliver leaves only by that opponent's choice:
    # read as the card's controller's own act on their own permanent (the
    # owner's ruling of 2026-12-14, "Out"). It was read as either side's.
    assert _granted("Hibernation Sliver") == [("move", False, "yours")]
    assert not card_key_view_links(test_card("Hibernation Sliver"), "bounce_tempo")
    assert "bounce_tempo" not in _keys("Hibernation Sliver")
    # Psionic Sliver: 'All Sliver creatures have "{T}: This creature deals 2
    # damage to any target and 3 damage to itself."' The self-damage is the
    # holder's own (yours); the "any target" damage hits another object and
    # stays either side's.
    assert sorted(_granted("Psionic Sliver")) == [
        ("damage", False, "yours"),
        ("damage", True, "either"),
        ("defense", True, "either"),
        ("loyalty", True, "either"),
    ]
    # Predatory Urge: 'Enchanted creature has "{T}: This creature deals damage
    # equal to its power to target creature. That creature deals damage equal
    # to its power to this creature."' (its ruling: "The controller of the
    # enchanted creature may activate the ability, not the controller of
    # Predatory Urge"): the damage back to the holder is yours, the bite on the
    # target either side's.
    assert sorted(_granted("Predatory Urge")) == [
        ("damage", False, "yours"),
        ("damage", True, "either"),
    ]


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Hibernation Sliver: its one removal link is now yours; theirs was
        # 0.0617 / 0.0543 / 0.1834.
        ("Hibernation Sliver", LIMITED, 0.0),
        ("Hibernation Sliver", BRAWL, 0.0),
        ("Hibernation Sliver", COMMANDER, 0.0),
        # Predatory Urge ({3}{G} Aura): the bite alone, its uses on the board
        # (0.5101 / 0.5643 / 0.6240 (before the hold's level; repinned after slice H)) times the timed kill level 0.915; the
        # holder's own damage no longer adds as much again. Was 0.9334 /
        # 1.0327 / 1.1419.
        # its host's {T}: .641 uses a copy seen, at the average creature's power, 2.22, a
        # creature of that toughness or less there on .746 of turns 5 to 11
        ("Predatory Urge", LIMITED, 0.641 * 0.746),
        (
            "Predatory Urge",
            BRAWL,
            0.313012,  # shapes-7: a counted amount comes at every use
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (
            "Predatory Urge",
            COMMANDER,
            0.7582,  # shapes-7: a counted amount comes at every use
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
    ids=_id,
)
def test_fix_1_movers_theirs(name, board, hand):
    assert impact(test_card(name), board, "theirs")[0] == pytest.approx(
        hand, abs=WITHIN
    )


# ── 2. "You own" is yours, everywhere ──────────────────────────────────────────


def test_an_or_of_permanents_you_own_is_yours():
    # Get Out: "Return one or two target creatures and/or enchantments you own
    # to your hand." Phase writes an ``Or`` of two owned filters; a permanent
    # you own is read as your own, a rescue (the owner's ruling of 2026-12-14,
    # "Yours, everywhere"; by the rules another player may control it, CR 110.2,
    # and Get Out's ruling: "can target any creatures and/or enchantments you
    # own, including ones controlled by other players"). It was either side's.
    card = test_card("Get Out")
    assert [link.whose for link in card_leave_links(card)] == ["yours"]
    assert not card_key_view_links(card, "bounce_tempo")
    keys = _keys("Get Out")
    assert "bounce_tempo" not in keys
    assert "counter_control" in keys  # "Counter target creature or enchantment spell"


@pytest.mark.parametrize(
    "name",
    [
        # "Return target creature you own to your hand."
        "Saving Grasp",
        # Leave: "Return any number of target permanents you own to your hand."
        "Leave // Chance",
        # "Choose target creature you own. (...) Return each chosen creature to
        # your hand."
        "The Eagles Are Coming!",
        # "Exile target permanent you own or control."
        "Telim'Tor's Edict",
        # "{T}: Put target permanent you own on the bottom of your library."
        "Tel-Jilad Stylus",
        "Reality Scramble",
        # "{1}, {T}: Exile target creature you own."
        "Northampton Farm",
        # Doubt: "you may return a nonland permanent you own to your hand"
        "Phenomenon Investigators",
        # "Shuffle all permanents you own into your library"
        "Glimpse of Tomorrow",
        # "{T}: Destroy target permanent you own." (its hand-written `removal`
        # key is that lane's own, not this read's)
        "Despotic Scepter",
    ],
)
def test_a_permanent_you_own_is_yours_everywhere(name):
    card = test_card(name)
    whose = {link.whose for link in card_leave_links(card)}
    assert whose
    assert whose <= {"yours", "self"}, whose


@pytest.mark.parametrize(
    ("board", "uses", "per_use"),
    [
        # Get Out ({U}{U} instant) on your own side: no longer a single-target
        # creature removal spell, so it arrives as an instant or sorcery of mana
        # value 2 (0.7823 / 0.8131 / 0.8672 (before the hold's level; repinned after slice H) of seen copies cast; was 0.7891 /
        # 0.8034 / 0.8650), each use returning one creature or enchantment of
        # yours (per use 1.6897 / 1.5767 / 1.6821, unchanged). Was 1.3333 /
        # 1.2667 / 1.4550; theirs was 1.1647 / 1.1430 / 1.4830 and is 0.
        (LIMITED, 0.7823, 1.6897),
        (
            BRAWL,
            0.6132,
            1.5767,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
        (COMMANDER, 0.684, 1.6821),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_fix_2_get_out(board, uses, per_use):
    card = test_card("Get Out")
    assert impact(card, board, "yours")[0] == pytest.approx(uses * per_use, abs=WITHIN)
    assert impact(card, board, "theirs")[0] == 0.0
    # out of the removal row; its counterspell still counts one removal event
    # (``roles.removals_a_game``): 1.1647 / 1.1430 / 1.4830 -> 1.0
    assert not removes_for_a_row(card, board)
    assert removals_a_game(card, board) == 1.0


# ── 3. Paroxysm: an Aura's destroy after a reveal ──────────────────────────────


def test_paroxysm_destroys_the_creature_it_enchants():
    # "At the beginning of the upkeep of enchanted creature's controller, that
    # player reveals the top card of their library. If that card is a land
    # card, destroy that creature. Otherwise, it gets +3/+3 until end of turn."
    # The destroy is of the enchanted creature (any player's: "Enchant
    # creature"), under the check of the revealed card; it was read as a
    # destroy of the revealed land card, on the "Land destruction" page.
    card = test_card("Paroxysm")
    (link,) = card_leave_links(card)
    assert (link.route, link.whose, link.types, link.conditional) == (
        "destroy",
        "either",
        ("Creature",),
        True,
    )
    assert not card_key_view_links(card, "land_destruction")
    assert "land_destruction" not in _keys("Paroxysm")


@pytest.mark.parametrize(
    ("board", "uses"),
    [
        # Paroxysm ({1}{R} Aura): one take (an Aura goes with the creature it
        # takes), in the share of seen copies of a 2-mana permanent cast
        # (0.8300 / 0.8533 / 0.8773 (before the hold's level; repinned after slice H), Yoke of the Damned's), at the timed kill
        # level 0.915 on their side, times how often the card on top is a land
        # ("If that card is a land card"): 17 lands of 40 cards, 0.425. It was
        # the one condition value 0.70 while the Aura's lines, which share one
        # key, named no line. It counts toward the removal row, but in
        # Commander it is under half of a plain kill (0.43), the row's line.
        (LIMITED, 0.8300),
        (
            BRAWL,
            0.7828,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
        (COMMANDER, 0.817),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_fix_3_paroxysm(board, uses):
    card = test_card("Paroxysm")
    theirs = impact(card, board, "theirs")[0]
    land = 17 / 40
    assert theirs == pytest.approx(uses * 0.915 * land, abs=WITHIN)
    assert impact(card, board, "yours")[0] == pytest.approx(uses * land, abs=WITHIN)
    assert removes_for_a_row(card, board) is (board is not COMMANDER)
    assert removals_a_game(card, board) == pytest.approx(theirs)


# ── 4. Lluwen, Imperfect Naturalist: a put from among the milled cards ─────────


def test_lluwen_puts_a_milled_card_no_permanent():
    # "When Lluwen enters, mill four cards, then you may put a creature or land
    # card from among the milled cards on top of your library." The card put
    # is in a graveyard (CR 701.17a), no permanent: no leave link (it was a
    # tuck of either player's creature or land), out of the removal row and
    # the "Land destruction" page; the put is a card a later draw finds (a
    # ``select``), as Glowspore Shaman's "a land card from your graveyard",
    # though only one of the cards Lluwen milled (``test_links_milled_set``).
    card = test_card("Lluwen, Imperfect Naturalist")
    assert not card_leave_links(card)
    assert "land_destruction" not in _keys("Lluwen, Imperfect Naturalist")
    assert [link.route for link in draw_links(card)] == ["select"]
    assert [link.route for link in draw_links(test_card("Glowspore Shaman"))] == [
        "select"
    ]


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=_id)
def test_fix_4_lluwen(board):
    # Was theirs 0.7972 / 0.8266 / 0.8408 (its removal events, in the removal
    # row on every board) and yours 0.8713 / 0.9034 / 0.9189; now 0 and out.
    # The cards it gains equal Glowspore Shaman's on every board (0.2069 /
    # 0.2146 / 0.2182: one filtered card from the same enters trigger of a
    # 2-mana creature).
    card = test_card("Lluwen, Imperfect Naturalist")
    assert impact(card, board, "theirs")[0] == 0.0
    assert impact(card, board, "yours")[0] == 0.0
    assert not removes_for_a_row(card, board)
    assert removals_a_game(card, board) == 0.0
    assert cards_gained(card, board) == pytest.approx(
        cards_gained(test_card("Glowspore Shaman"), board)
    )


# ── 5. Become Anonymous: a target "you own" with the owner dropped ─────────────


@pytest.mark.parametrize(
    ("board", "uses", "per_use"),
    [
        # Become Anonymous ({2}{U}{U} instant): "Exile target nontoken creature
        # you own and the top two cards of your library …". The exile is of
        # your own creature (item 2's reading of "you own"): theirs 0.6610 /
        # 0.6740 / 0.7697 -> 0, out of `exile_removal` and the removal row. On
        # your own side it now arrives as an instant of mana value 4, no
        # creature removal spell (0.7380 / 0.7667 / 0.8416 (before the hold's level; repinned after slice H) of seen copies (9.115 turns; repinned after slice L)
        # cast; was 0.7478 / 0.7626 / 0.8413), each use taking one creature of
        # yours (per use 0.9341 / 0.8716 / 0.8850, unchanged). Was 0.6985 /
        # 0.6647 / 0.7445.
        (LIMITED, 0.7380, 0.9341),
        (
            BRAWL,
            0.5233,
            0.8716,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
        (COMMANDER, 0.6153, 0.8850),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_fix_5_become_anonymous(board, uses, per_use):
    card = test_card("Become Anonymous")
    assert [link.whose for link in card_leave_links(card)] == ["yours"]
    assert "exile_removal" not in _keys("Become Anonymous")
    assert impact(card, board, "theirs")[0] == 0.0
    assert impact(card, board, "yours")[0] == pytest.approx(uses * per_use, abs=WITHIN)
    assert not removes_for_a_row(card, board)
    assert removals_a_game(card, board) == 0.0
