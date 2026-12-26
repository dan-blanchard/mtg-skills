"""Ten cards, each another kind of event, against a figure worked by hand from its text and
the counted input (``impact/readers-pins/triage.tsv``): the turns out after the arrival turn
times the event on your turn, all turns times it on the opponent's; a tenth either way."""

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import LIMITED, bodies
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("number", "card", "by_hand"),
    [
        # instants and sorceries: .420 x .95
        (cards_gained, "Archmage of Runes", 0.399),
        # it enters or attacks: .580 + .730 x .42, x .95
        (cards_gained, "Yuma, Proud Protector", 0.842),
        # a card discarded: 2.118 x .067 x .95
        (cards_gained, "Monument to Endurance", 0.135),
        # +1/+1 counters, .3 a turn: 2.334 x .3 x .95
        (cards_gained, "Hollowmurk Siege", 0.665),
        # any creature gone, both sides, 1.277, those that die (.76), nontoken .80, x .95
        (cards_gained, "Harvester of Souls", 0.738),
        # the first spell of a turn: 1.084 x .95
        (cards_gained, "Rashmi, Eternities Crafter", 1.030),
        # back from the graveyard at a Demon entering, .007 a turn over its later
        # turns, beside .457 x .093 found: it read .42, a card each time it had gone
        (cards_gained, "Blood Speaker", 0.053),
        # a Wizard of yours (FIN: .083 a turn), x .7 for the {1}: .083 x .7
        (bodies, "Inalla, Archmage Ritualist", 0.0581),
        # an enchantment .740, and beside it a Room unlocked whole .095 (its line's
        # second event), in the sets that ask
        (bodies, "Gremlin Tamer", 0.740 + 0.095),
    ],
)
def test_an_event_is_read_at_its_count(number, card, by_hand):
    assert by_hand * 0.9 < number(test_card(card), LIMITED) < by_hand * 1.1
