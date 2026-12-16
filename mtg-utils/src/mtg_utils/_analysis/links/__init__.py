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
* :mod:`~mtg_utils._analysis.links.draws` — "a card puts cards at a player's
  disposal, or lets them choose among cards" (CR 121.1, 121.5, 601.3, 111.10f
  / g / s, 701.20e; :func:`card_draw_links`). Nothing reads it yet.
* :mod:`~mtg_utils._analysis.links.life` — "a player gains or loses life, is
  dealt damage, or pays life" (CR 119.3, 120.3a, 119.4; :func:`card_life_links`).
  Nothing reads it yet.
* :mod:`~mtg_utils._analysis.links.countering` — "a spell or ability is
  countered" (CR 701.6a, 113.9; :func:`card_countering_links`). Nothing reads
  it yet.
* :mod:`~mtg_utils._analysis.links.enters` — "a permanent enters without being
  cast" (CR 601.2, 110.2a, 603.6a; :func:`card_enter_links`). Nothing reads it
  yet.
* :mod:`~mtg_utils._analysis.links.graveyard_moves` — "cards leave a graveyard
  for exile or a library, or never reach one" (CR 404.1, 614.6;
  :func:`card_graveyard_links`); its number is
  :mod:`~mtg_utils._analysis.links.graveyard_impact`. Nothing reads them yet.
* :mod:`~mtg_utils._analysis.links.cost_changes` — "a spell's or ability's cost is
  changed": one :class:`CostLink` per way a card's own text changes a cost
  (:func:`card_cost_links`). Nothing reads them yet.
* :mod:`~mtg_utils._analysis.links.labels` — named views over the links
  (removal, a sweep, a sacrifice outlet, making mana, gaining and selecting
  cards): membership by the rules alone.
"""

from __future__ import annotations

from mtg_utils._analysis.links.cost_changes import (
    CostLink,
    card_cost_links,
    cost_links,
)
from mtg_utils._analysis.links.countering import (
    CounteringLink,
    card_countering_links,
    countering_links,
)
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
from mtg_utils._analysis.links.draws import DrawLink, card_draw_links, draw_links
from mtg_utils._analysis.links.enters import EnterLink, card_enter_links, enter_links
from mtg_utils._analysis.links.graveyard_moves import (
    GraveyardLink,
    card_graveyard_links,
    graveyard_links,
)
from mtg_utils._analysis.links.life import LifeLink, card_life_links, life_links
from mtg_utils._analysis.links.mana import ManaLink, card_mana_links, mana_links

__all__ = [
    "CostLink",
    "CounteringLink",
    "DeathLink",
    "DeathWait",
    "DrawLink",
    "EnterLink",
    "GraveyardLink",
    "LifeLink",
    "ManaLink",
    "card_cost_links",
    "card_countering_links",
    "card_death_links",
    "card_death_waits",
    "card_draw_links",
    "card_enter_links",
    "card_graveyard_links",
    "card_leave_links",
    "card_life_links",
    "card_mana_links",
    "cost_links",
    "countering_links",
    "death_links",
    "death_waits",
    "draw_links",
    "enter_links",
    "feeds",
    "graveyard_links",
    "leave_links",
    "life_links",
    "mana_links",
    "unit_death_waits",
]
