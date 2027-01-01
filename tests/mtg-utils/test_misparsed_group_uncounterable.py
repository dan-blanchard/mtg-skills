"""``_card_ir.misparsed_shapes``: a group's "can't be countered" line phase types as
the card's own, rewritten to the group form phase writes for a group's line
(Destiny Spinner's, Lier's): the card reads no own kept part (CR 113.6g: only "an
object's ability that states it can't be countered" is the object's own; a
permanent's other abilities function only on the battlefield, 113.6)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import uncounterable_impact as uk
from mtg_utils._card_ir.misparsed_shapes import correct_misparsed_shapes
from mtg_utils.testkit import test_card, test_phase_records

LIMITED = im.BOARDS["limited"]

_GROUP = {
    "Thryx, the Sudden Storm": ("You", [{"type": "Cmc"}]),
    "Cunning Nightbonder": ("You", [{"type": "WithKeyword", "value": "Flash"}]),
    "Spider-Punk": (None, []),
}


def _static(rec: dict) -> dict:
    (line,) = [s for s in rec["static_abilities"] if s["mode"] == "CantBeCountered"]
    return line


# invariant: phase says it since v0.155.0, and the base has that pin
@pytest.mark.parametrize("name", ["Thryx, the Sudden Storm", "Cunning Nightbonder"])
def test_phase_says_whose_spells_cannot_be_countered(name):
    """Each was typed as the card's own line before v0.155.0."""
    (rec,) = test_phase_records(name)
    controller, props = _GROUP[name]
    line = _static(rec)
    spell, *asked = line["affected"]["filters"]
    assert spell == {"type": "StackSpell"}
    said = [p for part in asked for p in part["properties"]]
    assert {"type": "CastThisTurn", "caster": controller} in said
    assert {p["type"] for p in said} == {"CastThisTurn", *(p["type"] for p in props)}
    assert _static(correct_misparsed_shapes(rec)) == line


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Spider-Punk"])
def test_a_group_line_typed_as_the_cards_own_canary(name):
    """phase v0.133.0 types "Spells you cast ... can't be countered" as the card's
    own (``affected: SelfRef``); the stage writes the group's filter."""
    (rec,) = test_phase_records(name)
    assert _static(rec)["affected"] == {"type": "SelfRef"}, (
        "misparsed_shapes group's uncounterable line: RETIRE-READY — phase types "
        f"{name}'s line about other spells itself. Delete the row and this canary."
    )
    controller, props = _GROUP[name]
    after = _static(correct_misparsed_shapes(rec))["affected"]
    assert after["type"] == "Typed"
    assert after["controller"] == controller
    assert [p["type"] for p in after["properties"]] == [p["type"] for p in props]
    assert _static(rec)["affected"] == {"type": "SelfRef"}  # the input is untouched


@pytest.mark.parametrize(
    "name", ["Supreme Verdict", "Toski, Bearer of Secrets", "Abrupt Decay"]
)
def test_a_cards_own_line_is_left_alone(name):
    (rec,) = test_phase_records(name)
    assert correct_misparsed_shapes(rec) is rec


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Thryx, the Sudden Storm", uk.UNREAD_KIND),
        ("Cunning Nightbonder", uk.UNREAD_KIND),
        ("Spider-Punk", uk.SYMMETRIC),
    ],
)
def test_the_three_read_a_groups_line_and_no_own_kept_part(name, word):
    card = test_card(name)
    (link,) = [lk for lk in pr.card_protection_links(card) if lk.verb == uk.VERB]
    assert link.protects == "spells"
    for board in im.BOARDS.values():
        part = pi.link_protected(link, card, board)
        assert (part.value, part.word) == (0, word)
        assert uk.kept(card, board).parts == ()
        assert pi.protected(card, board).yours == 0
