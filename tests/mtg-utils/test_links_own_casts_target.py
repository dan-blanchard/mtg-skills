"""A spell with no legal target cannot be cast (CR 601.2c): what a removal spell's own
counted casts were aimed at was there, so its number takes no chance of that off them.
Real cards on limited's own board, which reads those casts (``own_casts``)."""

import pytest

from mtg_utils._analysis.links import own_counts
from mtg_utils._analysis.links.families import CARD_FAMILIES, FAMILIES, figures_of
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _took(name: str, side: str = "theirs") -> dict[str, float]:
    """What a seen copy takes of ``side``, by the figure's part."""
    fam = next(f for f in (*FAMILIES, *CARD_FAMILIES) if f.label == "removal")
    out: dict[str, float] = {}
    for one in figures_of(fam, test_card(name), LIMITED, None):
        if one.part.split(":")[0].split(",")[0] == side:
            out[one.part] = out.get(one.part, 0) + (one.value or 0)
    return out


def _casts(name: str) -> float:
    counted = own_counts.of(test_card(name))
    assert counted is not None
    return sum(counted.casts)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # each cast takes .915 of a creature (``Board.kill_level``: the rest are answered,
        # or taken back by its owner); damage .9 to .97 of those by its size
        ("Ride Down", 0.52, 0.59),  # .609 casts, .56; .16 with the wait for a blocker
        ("Fowl Strike", 0.21, 0.26),  # .262 casts, .24; .11 with a flier's chance
        ("Kill Shot", 0.5, 0.57),  # .586 casts, .54; .41
        ("Helicarrier Strike", 0.55, 0.65),  # .721 casts, .60: two damage or four; .46
        ("Focus Fire", 0.64, 0.73),  # .750 casts, .69; .52
        ("Razor Rings", 0.61, 0.7),  # .740 casts, .66; .50
        ("Smite the Monstrous", 0.48, 0.55),  # .558 casts, .51; .44
        ("Osseous Exhale", 0.6, 0.69),  # .716 casts, .65; .49
        ("You Cannot Pass!", 0.41, 0.49),  # .496 casts, .45; .15
    ],
)
def test_a_kill_spell_takes_what_its_casts_were_aimed_at(name, low, high):
    took = sum(_took(name).values())
    assert low < took < high
    assert took < _casts(name)


def test_a_spell_that_takes_no_creature_had_its_target_too():
    """ "Destroy target artifact", .486 casts of its own copies: .39 artifacts and .09
    artifact creatures, .19 in all with the chance that an opponent has one taken off."""
    took = _took("Skycrash")
    assert sum(took.values()) == pytest.approx(_casts("Skycrash"), abs=0.01)
    assert took["theirs: artifact"] > 0.3


# invariant: what it was cast for is not known, or the cast needed no such target
def test_where_the_casts_do_not_say_so_the_chance_stays():
    """ "Target artifact, enchantment, or creature with flying": .275 fliers, .205
    artifacts and .174 enchantments are .65 of its .665 casts, no more. "Another target
    creature that player controls" is the second of two (.74 casts, .37)."""
    wings = _took("Broken Wings")
    assert 0.25 < wings["theirs"] < 0.3
    assert 0.6 < sum(wings.values()) <= _casts("Broken Wings")
    fellowship = _took("Breaking of the Fellowship")
    assert 0.3 < fellowship["theirs"] < 0.45


# invariant: the cast had a creature of theirs, which says nothing of yours
def test_what_it_takes_of_your_own_has_to_be_there_still():
    """A creature of power four or more of your own is there on a quarter of the .558
    casts: .15."""
    own = _took("Smite the Monstrous", "yours")
    assert 0.1 < sum(own.values()) < 0.22
