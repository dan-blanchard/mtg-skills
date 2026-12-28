"""Lines whose own logged count said another number than their sheet (slice own-scale-1;
ADR-0070's amendment "a line your attack sets off"): each card's figure on limited
inside a range worked by hand from its text and its own logged uses."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

BOOSTS, DRAWS, EVENTS, LIFE = "boosts", "card draw", "effect events", "life"
BODIES, REMOVAL, TOKENS = "creature tokens' bodies", "removal", "tokens"
PLACED = "counters placed"


def _figure(name: str, family: str, part: str, board: str = "limited") -> float:
    read = vr.card_readout(test_card(name), BOARDS[board])
    return sum(
        figure.value
        for one in read.families
        if one.family == family
        for figure in one.figures
        if figure.part == part
    )


@pytest.mark.parametrize(
    ("unit", "mark"),
    [
        # your attack, whoever makes it (CR 508.3d): every deck attacks
        ("Bonny Pall, Clearcutter|1", oc.OWN),
        # each creature of yours tapped on your own turn is an attacker (CR 508.1f)
        ("Captain America, Living Legend|0", oc.OWN),
        # that one attacks alone (CR 506.5) asks nothing of the deck
        ("Cathedral of War|1", oc.OWN),
        # a keyword's own attack, which phase writes without the card
        ("Dalkovan Packbeasts|0", oc.OWN),
        # an opponent is attacked: by you
        ("Party Dude|4", oc.OWN),
        # an event nobody has read yet: nothing says other cards bring it
        ("Sharae of Numbing Depths|1", oc.OWN),
        ("Rigo, Streetwise Mentor|0", oc.OWN),
        # three attackers, a creature of power 4 or greater, a Bat, a Mount or Vehicle
        ("Seasoned Consultant|0", oc.CEILING),
        ("The Chief Warg|0", oc.CEILING),
        ("Zoraline, Cosmos Caller|0", oc.CEILING),
        ("Miriam, Herd Whisperer|1", oc.CEILING),
        # any player's attack, an attack on you
        ("Aurelia, the Law Above|0", oc.PRINTED_ONLY),
        ("Sabotage Strategist|1", oc.PRINTED_ONLY),
    ],
)
def test_your_attack_is_not_what_other_cards_do(unit, mark):
    assert oc.mark(test_card(unit.partition("|")[0]), unit) == mark


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # 2.27 logged, one for each creature that attacked: as it stands
        ("Captain America, Living Legend", EVENTS, "Untap: yours", 2.1, 2.4),
        # 1.05 logged x .334 / .454, the attack turns with a creature of power 4
        ("The Chief Warg", DRAWS, "yours", 0.66, 0.82),
        ("The Chief Warg", LIFE, "yours", -0.82, -0.66),
        # 1.08 logged of any attack, a card each
        ("Bonny Pall, Clearcutter", DRAWS, "yours", 0.95, 1.15),
        ("Far Fortune, End Boss", LIFE, "theirs", 1.35, 1.65),
        # 1.73 logged Bats' attacks x .621 / 1.137, a life each; 2 life paid at .81 of
        # its .69 returns
        ("Zoraline, Cosmos Caller", LIFE, "yours", -0.3, 0.0),
        # her own Mercenary's ability each turn: 1.53 logged, a copy each
        ("Ertha Jo, Frontier Mentor", EVENTS, "CopySpell: yours", 1.3, 1.6),
        # .83 logged, her own arrival's tap nearly every time
        ("Sharae of Numbing Depths", DRAWS, "yours", 0.7, 0.9),
        # .217 logged x .226 / .517: the counter goes on the one that attacked, so
        # whether a Mount or a Vehicle is there is not asked again
        ("Miriam, Herd Whisperer", BOOSTS, PLACED, 0.08, 0.11),
        # 1.75 logged at the least, a counter for each nonland card of X discarded: the
        # count is the line's, not each size's of X
        ("Raffine, Scheming Seer", BOOSTS, PLACED, 1.2, 2.4),
    ],
)
def test_a_line_your_attack_sets_off_is_read_at_its_own_count(
    name, family, part, low, high
):
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("board", "low", "high"), [("commander", 0.6, 0.8), ("limited", 0.28, 0.38)]
)
def test_damage_of_a_grown_power_is_still_divided(board, low, high):
    """Orca, Siege Demon deals its power, five and a counter for each other creature
    that died, divided as you choose (CR 601.2d): two or three creatures, not one."""
    assert low <= _figure("Orca, Siege Demon", REMOVAL, "theirs", board) <= high
