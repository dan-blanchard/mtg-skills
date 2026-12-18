"""Two timing leftovers (ADR-0070's amendment "two timing leftovers").

Real cards (ADR-0056) through the public entries on the real boards, each
worked by hand from its oracle text and the board's inputs (the board's
reaches, the land and noncreature stays, data/arrival.json's rows,
data/stay.json's per-copy stay on limited;
``~/mtg/tuner-work/cause-graph/impact/slice-timing-leftovers/handwork.py``,
which calls no library timing or worth function) within a two-sided range
narrower than the move each test guards. The Great Mound's corrected value is
pinned with the leftovers it came from (``test_links_worth_leftovers.py``),
as are the look-alikes of the first cause that do not move: Cabal Coffers
("{2}, {T}: Add {B} for each Swamp you control"), a mana ability already
held a turn past its mana, and Wayfarer's Bauble ("{2}, {T}, Sacrifice this
artifact: …"), a nonland whose own tap takes none of the turn's lands. No
land in the pool has a costed use the mana number counts with no {T} in its
cost and a value above 0.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.mana import TAPPED_ENTRY
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card

#: A two-sided range around a value worked by hand: narrower than the
#: smallest move a test here guards (Krosan Verge on Commander, -18%).
WITHIN = 0.001


def _ids(x: object) -> str:
    return getattr(x, "name", str(x))


# ── 1. a land cannot pay for its own tap ability ──────────────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 2.8722),
        (BRAWL, 2.1991),
        (COMMANDER, 4.4365),
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_lands_costed_tap_ability_waits_for_other_lands(board, hand):
    """Krosan Verge: "This land enters tapped. {T}: Add {C}. {2}, {T},
    Sacrifice this land: Search your library for a Forest card and a Plains
    card, put them onto the battlefield tapped, then shuffle." The {T} taps
    the Verge itself (CR 107.5: "A permanent that's already tapped can't be
    tapped again to pay the cost"), so the {2} comes from two other lands:
    three lands, own turn 3, not turn 2. Used once, in the games that reach
    turn 3 with the Verge, played on turn 1, still out (weight 0.996003 on
    limited and Commander, 0.997 on Brawl), worth two tapped lands' mana
    from the next turn less the {2} and the Verge's own mana from turn 3 on:
    2.883769 on limited, 3.082746 on Brawl, 4.454338 on Commander, so 2.8722 (9.115 turns; repinned after slice L)
    / 3.0735 / 4.4365 mana. Timed from turn 2 it read 3.8617 / 4.0670 /
    5.4262. Its tapped entry is priced apart (``test_links_tapped_entry``)."""
    assert mana_made(
        test_card("Krosan Verge"), board, accepts=lambda link: link.kind != TAPPED_ENTRY
    ) == pytest.approx(hand, rel=WITHIN)
