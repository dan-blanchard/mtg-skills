"""Four phase misparses the exile-removal key exposed, fixed at their cause (ADR-0070's
amendment "four phase misparses the exile-removal key exposed"): each row of
``_card_ir/misparsed_shapes`` read through the links real cards take, and every mover's
number through the public entry (``impact``, ``bodies``) on the three real boards,
inside a two-sided range narrower than the move, around a value worked in the comment
from the card's oracle text and the number's own pieces."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, bodies, impact
from mtg_utils._analysis.links.labels import removes, removes_for_a_row
from mtg_utils.testkit import test_card, test_signals

#: The half-width of the range around a hand value, well inside every move.
WITHIN = 0.002

BOARDS = (LIMITED, BRAWL, COMMANDER)


def _id(value: object) -> str:
    """A parametrized case's id: a board by its name, anything else as is."""
    return getattr(value, "name", None) or str(value)


def _keys(name: str) -> set[str]:
    return {f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(name)}


# ── A self-exile returned transformed ───────────────────────────────────────

CHANDRA = "Chandra, Fire of Kaladesh // Chandra, Roaring Flame"


def test_chandra_exiles_herself_and_returns_transformed():
    # "{T}: Chandra deals 1 damage to target player or planeswalker. If Chandra
    # has dealt 3 or more damage this turn, exile her, then return her to the
    # battlefield transformed under her owner's control." The exile is the card
    # itself, back at once with its other face up (CR 712.11a), a new object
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
    # a return as another face is in no blink key, as her Magic Origins
    # siblings' (Kytheon, Hero of Akros; Jace, Vryn's Prodigy) (G122 (1))
    assert "self_blink|you|" not in keys
    assert "blink_flicker|you|enabler" not in keys


# ── Token copies parked, their delayed exile typed on the chosen creatures ──


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("board", "hand"),
    list(
        zip(BOARDS, (0.7380, 0.5232, 0.6153), strict=True)
    ),  # repinned: hold's level (slice H)
    ids=_id,  # repinned: Brawl length 8.225 (slice L)
)
def test_hate_mirage_exiles_the_tokens_it_made(board, hand):
    # "Choose up to two target creatures you don't control. For each of those
    # creatures, create a token that's a copy of that creature. Those tokens
    # gain haste. Exile them at the beginning of the next end step." The
    # tokens are the caster's (CR 111.2), and they are what is exiled: no
    # creature of another player leaves (main 0.6842 / 0.6978 / 0.7697 of the
    # opponents' creatures, in every removal row). By hand: one token a cast
    # (the token count takes "up to two" as one), in the share of seen copies
    # of a four-mana spell that are cast (``impact.cast_by``): 0.7380 /
    # 0.7667 / 0.8416 on limited / Brawl / Commander (main 0: the copies parked).
    card = test_card("Hate Mirage")
    (exile,) = card_leave_links(card)
    assert (exile.whose, exile.tokens_only, exile.reach, exile.delivery) == (
        "yours",
        True,
        "one",  # phase's ``LastCreated``, as many as the token count says
        "delayed",
    )
    assert not removes(exile)
    assert impact(card, board, "theirs")[0] == 0.0
    assert not removes_for_a_row(card, board)
    assert hand - WITHIN < bodies(card, board) < hand + WITHIN


def test_hate_mirage_keys_are_twinflames():
    keys = _keys("Hate Mirage")
    assert "exile_removal|you|" not in keys
    assert not any(k.startswith("keyword_grant_target|") for k in keys)
    assert {
        "end_step_sacrifice|you|",
        "keyword_bodies|you|haste",
        "token_copy_makers|you|",
    } <= keys


# ── "Tokens created with this creature" ─────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "reach"),
    [
        # "At the beginning of your upkeep, you may exile any number of tokens
        # created with this creature. If you do, put that many +1/+1 counters
        # on this creature." Its Tetravites only (CR 607.2c), which it creates
        # for its controller (CR 111.2): main read any token, either side,
        # 0.2072 / 0.4576 / 1.2137 of the opponents' permanents, in every
        # removal row. Your own side read 0.2713 / 0.6964 / 0.8982 of your
        # creatures until the own-token cleanups (ADR-0070's amendment of that
        # name): the link takes only its own tokens (``tokens_only``), which
        # the removal number does not count.
        ("Tetravus", "one"),
        # "Whenever a nontoken creature an opponent controls enters, create a
        # token that's a copy of that creature except it's an artifact in
        # addition to its other types. Then exile all other tokens created
        # with this creature." Main 0.2285 / 0.2982 / 1.2600; your own side
        # 0.2981 / 0.4210 / 0.6992 until the own-token cleanups.
        ("Faerie Artisans", "all"),
    ],
)
def test_tokens_created_with_the_card_are_yours(name, reach):
    card = test_card(name)
    (exile,) = card_leave_links(card)
    assert (exile.whose, exile.reach, exile.narrowed) == ("yours", reach, ("Token",))
    assert exile.tokens_only
    assert not removes(exile)
    assert "exile_removal|you|" not in _keys(name)
    for board in BOARDS:
        assert impact(card, board, "theirs")[0] == 0.0
        assert not removes_for_a_row(card, board)
        assert impact(card, board, "yours")[0] == 0.0


# ── A dug card's exile typed on an earlier target ───────────────────────────


@pytest.mark.parametrize(
    ("board", "theirs", "yours"),
    list(
        zip(
            BOARDS,
            (
                0.6924,
                0.524,
                0.6147,
            ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
            (
                0.7579,
                0.574,
                0.6583,
            ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
            strict=True,
        )
    ),
    ids=_id,
)
def test_nahiris_warcrafting_exiles_a_card_from_the_library(board, theirs, yours):
    # "Nahiri's Warcrafting deals 5 damage to target creature, planeswalker, or
    # battle. Look at the top X cards of your library, where X is the excess
    # damage dealt this way. You may exile one of those cards. …" The exiled
    # card is in the library, no permanent (CR 110.1): no exile link, the
    # damage links kept. The number is the damage link's own, its uses times
    # what one use takes (``impact.uses_by_turn``, ``per_use``): theirs
    # 0.7628 x 0.9078 / 0.7915 x 0.8810 / 0.8568 x 0.9019 = 0.6924 / 0.6973 / (9.115 turns; repinned after slice L)
    # 0.7728, yours 0.7628 x 0.9937 / 0.7915 x 0.9646 / 0.8568 x 0.9659 =
    # 0.7579 / 0.7635 / 0.8275 on limited / Brawl / Commander (main read the
    # exile of the damaged permanent: theirs 0.7247 / 0.7291 / 0.7897, yours
    # 0.7920 / 0.7968 / 0.8631). It stays in every removal row. (9.115 turns; repinned after slice L)
    card = test_card("Nahiri's Warcrafting")
    links = card_leave_links(card)
    assert not [link for link in links if link.to == "exile"]
    assert {link.route for link in links} == {"damage", "loyalty", "defense"}
    assert theirs - WITHIN < impact(card, board, "theirs")[0] < theirs + WITHIN
    assert yours - WITHIN < impact(card, board, "yours")[0] < yours + WITHIN
    assert removes_for_a_row(card, board)
    assert "exile_removal|you|" not in _keys("Nahiri's Warcrafting")
    assert "removal|you|" in _keys("Nahiri's Warcrafting")
