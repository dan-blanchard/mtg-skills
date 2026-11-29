"""Links derived from the rules and the parsed cards, one event family at a time.

A link says what a card's own text can make happen; a wait says what a card's
trigger watches for. Each carries facts (the route, the rule, certain or not,
whose object, how it is delivered, whether it repeats) and never a verdict: no
card is ruled in or out here, relevance is left to whatever scores the link.

* :mod:`~mtg_utils._analysis.links.deaths` — "a permanent leaves the
  battlefield" (:func:`card_leave_links`), and its slice "a creature dies" (CR
  700.4, :func:`card_death_links`).
* :mod:`~mtg_utils._analysis.links.death_rules` — the gate on the rules side.
* :mod:`~mtg_utils._analysis.links.mana` — "a card makes mana or a land
  available" (CR 106.3, 305.2, 305.4; :func:`card_mana_links`).
* :mod:`~mtg_utils._analysis.links.mana_impact` — the mana number: the extra
  mana a card is expected to give its controller over a game, on the removal
  number's board (``links.impact``). Nothing reads it yet.
* :mod:`~mtg_utils._analysis.links.labels` — named views over the links
  (removal, a sweep, a sacrifice outlet, making mana): membership by the rules
  alone.
"""

from __future__ import annotations

from mtg_utils._analysis.links.deaths import (
    DeathLink,
    DeathWait,
    card_death_links,
    card_death_waits,
    card_leave_links,
    death_links,
    death_waits,
    feeds,
    leave_links,
    unit_death_waits,
)
from mtg_utils._analysis.links.mana import ManaLink, card_mana_links, mana_links

__all__ = [
    "DeathLink",
    "DeathWait",
    "ManaLink",
    "card_death_links",
    "card_death_waits",
    "card_leave_links",
    "card_mana_links",
    "death_links",
    "death_waits",
    "feeds",
    "leave_links",
    "mana_links",
    "unit_death_waits",
]
