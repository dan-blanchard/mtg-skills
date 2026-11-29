"""The rules side of the "a creature dies" family: every rule that destroys,
sacrifices or puts a permanent into a graveyard, each one classified.

``test_links_deaths``'s roster gate proves every phase effect was classified. This
is the matching gate on the rules: two saved searches of the Comprehensive Rules
(:data:`SEARCHES`), and a row in :data:`RULES` for every rule they hit, saying
where ``links.deaths`` reads it or why it makes no creature die. A rule a new
Comprehensive Rules release adds fails ``test_death_rules_match_the_newest_local_cr``
(run where a ``download-rules`` file sits in the repo; none in CI) until someone
classifies it.

A row is ``(kind, detail)``:

* ``route`` — a :data:`deaths.ROUTES` key: the rule is that route.
* ``keyword`` — a :data:`deaths.KEYWORD_SACRIFICES` key: the keyword's own rule
  sacrifices a creature and phase leaves it to its engine.
* ``node`` — phase types the rule's sacrifice as an effect node of the card
  (the ``Sacrifice`` tag ``deaths.EFFECT_ROUTES`` reads).
* ``state`` — a state-based action ``deaths.death_links`` reads off the card's
  own type line.
* ``restates`` — the rule repeats another row's rule (its number).
* ``other`` — the permanent it moves is no creature, or it never left the
  battlefield (a spell, from the stack).
* ``mention`` — the rule names the action without instructing it.
* ``gap`` — it can make a creature die and nothing reads it yet.
"""

from __future__ import annotations

from typing import Any

from mtg_utils.rules_lookup import grep_rules

#: The saved searches, over each rule's text: a permanent put into a graveyard
#: or destroyed, and every use of "sacrifice" or "destroy".
SEARCHES: tuple[str, ...] = (
    (
        r"put into (?:its|their) owners?.{0,2} graveyards?"
        r"|(?:is|are|and) destroyed"
        r"|from the battlefield (?:directly )?to its owner.s graveyard"
    ),
    r"\bsacrific\w*|\bdestroy\w*",
)

_TOKEN = "a predefined noncreature token sacrifices itself"
_SPELL = "a spell, from the stack"
_AURA = "an Aura"
_BATTLE = "a battle"
_COST = "costs may include a sacrifice"

RULES: dict[str, tuple[str, str]] = {
    # ── the routes ───────────────────────────────────────────────────────────
    "701.8a": ("route", "destroy"),
    "701.21a": ("route", "sacrifice"),
    "704.5f": ("route", "shrink"),
    "704.5g": ("route", "damage"),
    # Any damage from a deathtouch source: the damage route, read as uncertain.
    "704.5h": ("route", "damage"),
    "704.5j": ("route", "legend"),
    # Damage to a planeswalker or a battle, read by the wider walk only
    # (``deaths.leave_links``). A planeswalker that is also a creature dying
    # this way is in no death link (a gap).
    "704.5i": ("route", "loyalty"),
    "704.5v": ("route", "defense"),
    # ── keywords phase leaves to its engine ──────────────────────────────────
    "702.48a": ("keyword", "Offering"),
    "702.72a": ("keyword", "Champion"),
    "702.82a": ("keyword", "Devour"),
    "702.82c": ("keyword", "Devour"),
    "702.110a": ("keyword", "Exploit"),
    "702.119a": ("keyword", "Emerge"),
    "702.119b": ("keyword", "Emerge"),
    "702.141a": ("keyword", "Encore"),
    "702.147a": ("keyword", "Decayed"),
    "702.152a": ("keyword", "Blitz"),
    "702.153a": ("keyword", "Casualty"),
    "702.166a": ("keyword", "Bargain"),
    "702.181a": ("keyword", "Mobilize"),
    # ── keywords phase types as the card's own Sacrifice node ────────────────
    "702.24a": ("node", "cumulative upkeep"),
    "702.30a": ("node", "echo"),
    "702.32a": ("node", "fading"),
    "702.63a": ("node", "vanishing"),
    "702.63b": ("node", "vanishing"),
    "702.71a": ("node", "transfigure"),
    "702.74a": ("node", "evoke"),
    "702.86a": ("node", "annihilator"),
    # ── a state-based action read off the type line ──────────────────────────
    "704.5s": ("state", "a Saga creature is sacrificed after its last chapter"),
    "715.4": ("restates", "704.5s"),
    # ── gaps ─────────────────────────────────────────────────────────────────
    "303.4d": ("gap", "an Aura that is also a creature (an animated Aura)"),
    "701.54c": ("gap", "the Ring: the blocker's controller sacrifices it"),
    # A Food can be a creature (Tough Cookie, an Artifact Creature — Food
    # Golem), and phase's Forage effect is unread (deaths.UNREAD_LEAVE_EFFECTS).
    "701.61a": ("gap", "forage sacrifices a Food, which can be a creature"),
    # A world enchantment animated into a creature (Opalescence) is one, as an
    # animated Aura is for 303.4d.
    "704.5k": ("gap", "the world rule, for a world permanent animated"),
    # ── restatements ─────────────────────────────────────────────────────────
    "120.6": ("restates", "704.5g"),
    "302.7": ("restates", "704.5g"),
    "702.2b": ("restates", "704.5h"),
    "122.1e": ("restates", "704.5i"),
    "306.9": ("restates", "704.5i"),
    "702.48b": ("restates", "702.48a"),
    "702.48c": ("restates", "702.48a"),
    "702.82b": ("restates", "702.82a"),
    "702.110b": ("restates", "702.110a"),
    "702.119c": ("restates", "702.119a"),
    # ── no creature, or never on the battlefield ─────────────────────────────
    "111.10a": ("other", _TOKEN),
    "111.10b": ("other", _TOKEN),
    "111.10c": ("other", _TOKEN),
    "111.10e": ("other", _TOKEN),
    "111.10f": ("other", _TOKEN),
    "111.10g": ("other", _TOKEN),
    "111.10s": ("other", _TOKEN),
    "111.10t": ("other", _TOKEN),
    "111.10u": ("other", _TOKEN),
    "111.10v": ("other", _TOKEN),
    "122.1g": ("other", _BATTLE),
    "303.4c": ("other", _AURA),
    "303.4g": ("other", _SPELL),
    "303.4i": ("other", _SPELL),
    "303.7a": ("other", "a Role"),
    "304.2": ("other", _SPELL),
    "307.2": ("other", _SPELL),
    "310.7": ("other", _BATTLE),
    "310.8": ("other", _BATTLE),
    "310.11": ("other", _BATTLE),
    "608.2b": ("other", _SPELL),
    "608.2n": ("other", _SPELL),
    "608.3b": ("other", _SPELL),
    "701.6a": ("other", _SPELL),
    "701.27j": ("other", _SPELL),
    "701.28h": ("other", _SPELL),
    "702.16c": ("other", _AURA),
    "702.89a": ("other", "umbra armor destroys the Aura"),
    "704.5m": ("other", _AURA),
    "704.5w": ("other", _BATTLE),
    "704.5x": ("other", _BATTLE),
    "704.5y": ("other", _BATTLE),
    "704.5z": ("other", "a Role"),
    "712.11b": ("other", _SPELL),
    "801.8": ("other", _AURA),
    # ── mentions ─────────────────────────────────────────────────────────────
    "118.10": ("mention", "one payment pays one cost"),
    "120.5": ("mention", "damage itself destroys nothing"),
    "122.1c": ("mention", "a shield counter replaces destruction"),
    "122.9": ("mention", "counters on a sacrificed object"),
    "208.1": ("mention", "what toughness means"),
    "302.4b": ("mention", "what toughness means"),
    "400.6": ("mention", "simultaneous zone changes"),
    "404.1": ("mention", "what a graveyard holds"),
    "408.1": ("mention", "the command zone"),
    "508.1h": ("mention", _COST),
    "509.1d": ("mention", _COST),
    "510.1c": ("mention", "a blocker that is gone"),
    "510.1d": ("mention", "an attacker that is gone"),
    "601.2f": ("mention", _COST),
    "603.10a": ("mention", "triggers that look back in time"),
    "608.2c": ("mention", "later text modifying earlier text"),
    "610.1": ("mention", "what a one-shot effect is"),
    "614.8": ("mention", "regeneration replaces destruction"),
    "701.8": ("mention", "the heading"),
    "701.8b": ("mention", "which events are destruction (PAST_INDESTRUCTIBLE)"),
    "701.19a": ("mention", "regeneration replaces destruction"),
    "701.19b": ("mention", "regeneration replaces destruction"),
    "701.21": ("mention", "the heading"),
    "702.12b": ("mention", "indestructible (PAST_INDESTRUCTIBLE)"),
    "702.16n": ("mention", "protection that does not remove an Aura"),
    "702.16p": ("mention", "protection that does not remove an Aura"),
    "713.8a": ("mention", "the order of a melded permanent's cards"),
    "731.3a": ("mention", "the order of a merged permanent's cards"),
}


def rules_hit(parsed: dict[str, Any]) -> frozenset[str]:
    """The numbers of every rule in a parsed Comprehensive Rules
    (``rules_lookup.load_rules``) one of :data:`SEARCHES` matches."""
    return frozenset(
        match["number"]
        for pattern in SEARCHES
        for match in grep_rules(parsed, pattern, limit=len(parsed["rules"]))
    )
