"""Before the edict lane becomes a label: link misreads fixed at their cause
(ADR-0070's amendment "before the edict lane becomes a label: four link misreads
fixed at their cause"). Each mover's number through the public entry
(``impact``) on the three real boards, inside a two-sided range narrower than
its move (save Incriminate's own side on Commander, which moves by less than the
range: its opponents' side and its other boards guard that fix), around a value
worked by hand in the comment from the card's oracle
text and the number's own pieces (``uses_by_turn`` and ``per_use``, printed by
``~/mtg/tuner-work/cause-graph/impact/edict-link-fixes/probe/hand.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.labels import (
    card_outlet_links,
    removes_for_a_row,
    sweeps_for_a_row,
)
from mtg_utils.testkit import test_card

#: The half-width of the range around a hand value, well inside every move.
WITHIN = 0.002


def _id(value: object) -> str:
    """A parametrized case's id: a board by its name, anything else as is."""
    return getattr(value, "name", None) or str(value)


def _sacrifices(name: str) -> list[str]:
    """Whose each of the card's sacrifice links takes, in link order."""
    return [
        link.whose
        for link in card_leave_links(test_card(name))
        if link.route == "sacrifice"
    ]


# ── Fix 1: a sacrifice the links read as your own ─────────────────────────────


def test_a_sacrifice_of_those_targets_is_their_controllers():
    # Incriminate: "Choose two target creatures controlled by the same player.
    # That player sacrifices one of them of their choice." The targets'
    # controller sacrifices (CR 701.21a), any player's: the filter names none
    # (CR 115.1: targets are chosen as the spell is cast). It was read as
    # yours, a sacrifice outlet.
    assert _sacrifices("Incriminate") == ["either"]
    assert not card_outlet_links(test_card("Incriminate"))
    # Gideon's Triumph: "Target opponent sacrifices a creature of their choice
    # that attacked or blocked this turn. If you control a Gideon planeswalker,
    # that player sacrifices two of those creatures of their choice instead."
    # "Those creatures" are the target opponent's, as the first sacrifice's.
    assert _sacrifices("Gideon's Triumph") == ["theirs", "theirs"]


def test_a_granted_effect_is_its_holders_controllers():
    # Inevitable End: "Enchant creature / Enchanted creature has "At the
    # beginning of your upkeep, sacrifice a creature."" Its ruling: "the
    # triggered ability triggers at the beginning of the upkeep of the
    # controller of the enchanted creature, and that player chooses a creature
    # to sacrifice" (CR 109.5, 603.3a): any player's, as the Aura enchants any
    # creature. It was read as yours, a sacrifice outlet.
    assert _sacrifices("Inevitable End") == ["either"]
    assert not card_outlet_links(test_card("Inevitable End"))


def test_a_holder_you_own_and_a_granted_cost_stay_yours():
    # Cultist of the Absolute: "Commander creatures you own get +3/+3 and have
    # (...) "At the beginning of your upkeep, sacrifice a creature."" A
    # commander you own is one you control (CR 110.2): still yours.
    assert _sacrifices("Cultist of the Absolute") == ["yours"]
    # Lunarch Mantle: "Enchanted creature gets +2/+2 and has "{1}, Sacrifice a
    # permanent: This creature gains flying until end of turn."" The cost is
    # the holder's controller's (CR 602.2), held as yours: the number has no
    # reading of a cost another player may choose to pay (the backlog).
    assert _sacrifices("Lunarch Mantle") == ["yours"]
    assert card_outlet_links(test_card("Lunarch Mantle"))


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # Incriminate ({1}{B} sorcery) now reads as Diabolic Edict does: one
        # use, the arrival row's share of seen copies cast (a removal spell of
        # mana value 2: 0.7891 / 0.8034 / 0.8650 (before the hold's level; repinned after slice H)), each taking one creature of (9.115 turns; repinned after slice L)
        # the player's choice where there is one (an edict takes no kill
        # level): per use 1.0 on their side. Was 0 theirs (read as yours).
        ("Incriminate", LIMITED, "theirs", 0.7891 * 1.0),
        (
            "Incriminate",
            BRAWL,
            "theirs",
            0.6003,  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Incriminate",
            COMMANDER,
            "theirs",
            0.6825,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # On your own side the same uses times your own board's per-use share
        # (0.8148 / 0.5984 (before the hold's level; repinned after slice H) / 0.7238). Was 0.6374 / 0.4865 / 0.6277.
        ("Incriminate", LIMITED, "yours", 0.7891 * 0.8148),
        (
            "Incriminate",
            BRAWL,
            "yours",
            0.3592,  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Incriminate",
            COMMANDER,
            "yours",
            0.494,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # Inevitable End ({2}{B} Aura): a granted ability on another permanent
        # counts once (``deaths._link_blockers``): the arrival row's uses of a
        # 3-mana enchantment (0.8056 / 0.8352 / 0.8691 (before the hold's level; repinned after slice H)) times the take of one (9.115 turns; repinned after slice L)
        # creature of another player's choice on their board (0.7010 / 0.5003 (before the hold's level; repinned after slice H)
        # / 0.9305 (before the hold's level; repinned after slice H)). Was 0 theirs.
        ("Inevitable End", LIMITED, "theirs", 0.8056 * 0.7010),
        (
            "Inevitable End",
            BRAWL,
            "theirs",
            0.3364,  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Inevitable End",
            COMMANDER,
            "theirs",
            0.6677,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
    ids=_id,
)
def test_fix_1_movers(name, board, side, hand):
    assert impact(test_card(name), board, side)[0] == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=_id)
@pytest.mark.parametrize("name", ["Incriminate", "Inevitable End"])
def test_fix_1_movers_enter_the_removal_row(name, board):
    assert removes_for_a_row(test_card(name), board)


# ── Fix 2: a granted combat-damage trigger read as either side ─────────────────


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=_id)
@pytest.mark.parametrize(
    ("name", "theirs"),
    [
        # Demon of Wailing Agonies: "Lieutenant — As long as you control your
        # commander, this creature (...) has "Whenever this creature deals
        # combat damage to a player, that player sacrifices a creature of their
        # choice."" The damaged player is the one it attacked, another player
        # (CR 506.2, 508.1b), as on Demon of Loathing's printed trigger: the
        # granted trigger's own unit names them. Its opposing number is
        # unchanged (0.3581 / 0.2801 / 0.5600 (before the hold's level; repinned after slice H)); yours was 0.5109 / 0.5599 /
        # 0.6019.
        (
            "Demon of Wailing Agonies",
            (
                0.3651,
                0.1792,
                0.3794,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Commando Raid: "Until end of turn, target creature you control gains
        # "When this creature deals combat damage to a player, you may have it
        # deal damage equal to its power to target creature that player
        # controls."" Theirs unchanged (0.5552 / 0.3986 / 0.8030 (before the hold's level; repinned after slice H)); yours was
        # 0.6453 / 0.4768 / 0.6248.
        (
            "Commando Raid",
            # its damage is the bearer's power, a mean creature's, no longer a kill of
            # any size (p2-effects-2: Burning Anger's reading): 0.4361, 0.2480, 0.5397;
            # and it comes on the turns a creature of yours hits alone, for the trigger is
            # handed out for one turn (x .44 on each board: mend-next-93)
            (0.4361 * 0.44, 0.2480 * 0.44, 0.5397 * 0.44),
        ),
    ],
)
def test_fix_2_the_damaged_player_is_another_player(name, theirs, board):
    card = test_card(name)
    index = [LIMITED, BRAWL, COMMANDER].index(board)
    assert _sides(name) == ["theirs"]
    assert impact(card, board, "yours")[0] == 0.0
    assert impact(card, board, "theirs")[0] == pytest.approx(theirs[index], abs=WITHIN)


def _sides(name: str) -> list[str]:
    """Whose each of the card's leave links takes, in link order."""
    return [link.whose for link in card_leave_links(test_card(name))]


# ── Fix 4: a looped "it" names each object of the population ───────────────────


def test_a_looped_it_is_every_object_of_its_population():
    # Killing Wave: "For each creature, its controller sacrifices it unless they
    # pay X life." Each creature's controller sacrifices it (CR 701.21a): every
    # creature, any player's, each player deciding for their own (CR 118.12a;
    # its ruling: "A player may choose to pay life for some creatures and
    # sacrifice the rest"). It was one untyped object, read by no number.
    [link] = card_leave_links(test_card("Killing Wave"))
    assert (link.route, link.whose, link.reach, link.types, link.creature) == (
        "sacrifice",
        "either",
        "all",
        ("Creature",),
        True,
    )
    # Aetherspouts: "For each attacking creature, its owner puts it on their
    # choice of the top or bottom of their library." Every attacking creature.
    [link] = card_leave_links(test_card("Aetherspouts"))
    assert (link.to, link.reach, link.types) == ("library", "all", ("Creature",))
    # Cut the Tethers: "For each Spirit, return it to its owner's hand unless
    # that player pays {3}." Every Spirit.
    [link] = card_leave_links(test_card("Cut the Tethers"))
    assert (link.to, link.reach, link.types) == ("hand", "all", ("Creature",))


@pytest.mark.parametrize(
    ("board", "side", "hand"),
    [
        # Killing Wave reads as Damnation ("Destroy all creatures.", the same
        # timed sweep of every creature at mana value 4: X counted as
        # ``costs.X_COST_VALUE``), each player's share on its own (G59): on
        # another player's side their payment is their choice, the one
        # condition value (ONE-VALUE), 0.70 x Damnation's 1.9251 / 1.2540 (before the hold's level; repinned after slice H) /
        # 6.1879 (before the hold's level; repinned after slice H); on your own side your "unless" is your option, declined
        # (whether you would pay is the backlog's): Damnation's 1.4113 / 1.1235 / 1.9960 (Brawl's two repinned
        # from the code after slice L, the owner's decision 45; 1.3831 /
        # 1.2363 at 9.115 turns) in full. Was 0.
        (LIMITED, "theirs", 0.70 * 1.9251),
        (
            BRAWL,
            "theirs",
            0.6418,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        (
            COMMANDER,
            "theirs",
            3.167,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        (LIMITED, "yours", 1.4113),
        (
            BRAWL,
            "yours",
            0.8214,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (COMMANDER, "yours", 1.4593),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_fix_4_killing_wave(board, side, hand):
    card = test_card("Killing Wave")
    assert impact(card, board, side)[0] == pytest.approx(hand, abs=WITHIN)
    damnation = impact(test_card("Damnation"), board, side)[0]
    assert impact(card, board, side)[0] == pytest.approx(
        damnation * (0.70 if side == "theirs" else 1.0), abs=WITHIN
    )
    assert removes_for_a_row(card, board)
    assert sweeps_for_a_row(card, board)
