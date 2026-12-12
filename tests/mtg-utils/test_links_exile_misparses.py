"""Four phase misparses the exile-removal key exposed, fixed at their cause (ADR-0070's
amendment "four phase misparses the exile-removal key exposed"): each row of
``_card_ir/misparsed_shapes`` read through the links real cards take, and every mover's
number through the public entry (``impact``, ``bodies``) on the three real boards,
inside a two-sided range narrower than the move, around a value worked in the comment
from the card's oracle text and the number's own pieces."""

from __future__ import annotations

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.labels import removes
from mtg_utils.testkit import test_card, test_signals


def _keys(name: str) -> set[str]:
    return {f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(name)}


# ── A self-exile returned transformed ───────────────────────────────────────

CHANDRA = "Chandra, Fire of Kaladesh // Chandra, Roaring Flame"


def test_chandra_exiles_herself_and_returns_transformed():
    # "{T}: Chandra deals 1 damage to target player or planeswalker. If Chandra
    # has dealt 3 or more damage this turn, exile her, then return her to the
    # battlefield transformed under her owner's control." The exile is the card
    # itself, back at once with its other face up (CR 712.14a), a new object
    # (CR 400.7): a blink as a link fact (G124), under its condition, and no
    # removal; the damage to the target stays.
    exiles = [
        link for link in card_leave_links(test_card(CHANDRA)) if link.to == "exile"
    ]
    assert [(x.whose, x.back, x.conditional, removes(x)) for x in exiles] == [
        ("self", "blink", True, False)
    ]
    assert any(
        link.route == "loyalty" and link.targeted and removes(link)
        for link in card_leave_links(test_card(CHANDRA))
    )
    keys = _keys(CHANDRA)
    assert "exile_removal|you|" not in keys
    # her Magic Origins siblings' keys (Kytheon, Hero of Akros; Jace, Vryn's
    # Prodigy): the maker view takes a transformed return out later (G122 (1))
    assert {"self_blink|you|", "blink_flicker|you|enabler"} <= keys
