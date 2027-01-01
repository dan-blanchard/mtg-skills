"""The terms of an instruction (``_analysis.links.terms``, ADR-0070's amendment
"a ruling reaches its reason, and the terms of an instruction"), slice 1: the
record, read by nothing.

* the roster gates: every phase condition, quantity, cost leaf, wrapper /
  trigger / replacement field, player reference and outcome container has a
  place in the record or a reason it has none, so a new phase shape fails here
  until classified;
* coverage: every raw gating feature the scout's census found has a place, and
  every link and wait the four link families make on the testkit's cards has a
  record at its key;
* golden records: the whole record of one instruction of a real card, worked
  from its oracle text;
* the record is positional and read by nothing.
"""

from __future__ import annotations

import copy
import dataclasses
import functools
import json
import re
import sys
from pathlib import Path

import pytest

from mtg_utils._analysis.links import bodies, deaths, draws, mana, supplies
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.terms import (
    After,
    Choice,
    Condition,
    Decider,
    Outcome,
    Payment,
    Terms,
    TermsKey,
)
from mtg_utils._card_ir.crosswalk.reads import TypedMirrorNode
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


@functools.cache
def _schema() -> dict:
    return json.loads((FIXTURES / "phase_mirror_schema.json").read_text())


def _tagged(*ckeys: str) -> set[str]:
    return {x["tag"] for x in _schema()["tagged"] if x["ckey"] in ckeys}


def _struct_fields(*ckeys: str) -> set[str]:
    out: set[str] = set()
    for x in _schema()["structs"]:
        if x["ckey"] in ckeys:
            out |= set(x["fields"])
    return out


def K(origin: str, unit: int, path: tuple) -> TermsKey:  # noqa: N802
    """A key of the card under test (its face is filled in by ``_faceless``)."""
    return TermsKey("~", origin, unit, path)


def _faceless(value: object) -> object:
    """``value`` with every key's face written ``~``."""
    if isinstance(value, TermsKey):
        return value._replace(face="~")
    if isinstance(value, tuple):
        return tuple(_faceless(v) for v in value)
    if isinstance(value, (Terms, After, Outcome)):
        return dataclasses.replace(
            value,
            **{
                f.name: _faceless(getattr(value, f.name))
                for f in dataclasses.fields(value)
                if isinstance(getattr(value, f.name), (TermsKey, tuple, After))
            },
        )
    return value


# ── the roster gates ───────────────────────────────────────────────────────────


def _homeless_conditions(schema: dict) -> set[str]:
    known = (
        tm.CONDITION_COMBINATORS
        | set(tm.CONDITION_GROUPS)
        | tm.MODE_AS_ENTERED
        | set(tm.NOT_TERMS_CONDITIONS)
        | set(tm.UNPLACED_CONDITIONS)
    )
    written = {
        x["tag"]
        for x in schema["tagged"]
        if x["ckey"] in ("condition", "conditions", "per_player_condition")
    }
    return written - known


def _homeless_quantities(schema: dict) -> set[str]:
    written = {x["tag"] for x in schema["tagged"] if x["ckey"] == "qty"}
    return written - set(tm.QUANTITY_GROUPS)


def _homeless_cost_leaves(schema: dict) -> set[str]:
    written = {x["tag"] for x in schema["tagged"] if x["ckey"] in ("cost", "costs")}
    return written - tm.COST_COMBINATORS - set(tm.COST_WHAT) - set(tm.UNPLACED_COSTS)


def _homeless_players(schema: dict) -> set[str]:
    from mtg_utils._card_ir.crosswalk import reads as r

    named = {
        *r._YOU_SLOT_TAGS,
        *r._CHOSEN_SLOT_TAGS,
        *r._OPPONENT_SLOT_TAGS,
        *r._EVERY_PLAYER_TAGS,
        *r.OBJECT_CONTROLLER_TAGS,
        "ScopedPlayer",
        "TriggeringPlayer",
        "Typed",
    }
    written = {
        x["tag"]
        for x in schema["tagged"]
        if x["ckey"] in ("payer", "optional_player", "target_chooser")
    }
    return written - named - set(tm.UNSIDED_PLAYERS)


def _homeless_trigger_fields(schema: dict) -> set[str]:
    fields: set[str] = set()
    for x in schema["structs"]:
        if x["ckey"] in ("triggers", "trigger"):
            fields |= set(x["fields"])
    return fields - set(tm.TRIGGER_FIELDS)


def test_every_phase_condition_has_a_place():
    """Each condition phase writes (an ability's, a trigger's, a static's, a
    replacement's, an ``And`` / ``Or`` part, a per-player one) is a combinator,
    a condition of one of the record's groups, a mode chosen as the permanent
    entered (a free choice), a delayed trigger's when (no term) or a leaf the
    record cannot place, with its reason. A new phase condition fails here."""
    missing = _homeless_conditions(_schema())
    assert not missing, f"conditions with no place in the record: {sorted(missing)}"


def test_the_gates_fail_on_a_new_phase_shape():
    """The independent review's scratch-schema mutation, kept: a condition
    tag, a cost leaf, a quantity, a payer and a trigger field phase does not
    write today each fail their gate, by name."""
    schema = copy.deepcopy(_schema())
    schema["tagged"] += [
        {"ckey": "condition", "tag": "BrandNewCondition", "count": 1, "fields": {}},
        {"ckey": "cost", "tag": "BrandNewCost", "count": 1, "fields": {}},
        {"ckey": "qty", "tag": "BrandNewQuantity", "count": 1, "fields": {}},
        {"ckey": "payer", "tag": "BrandNewPayer", "count": 1, "fields": {}},
    ]
    trigger = next(x for x in schema["structs"] if x["ckey"] in ("triggers", "trigger"))
    trigger["fields"] = {**trigger["fields"], "brand_new_field": {}}
    assert _homeless_conditions(schema) == {"BrandNewCondition"}
    assert _homeless_cost_leaves(schema) == {"BrandNewCost"}
    assert _homeless_quantities(schema) == {"BrandNewQuantity"}
    assert _homeless_players(schema) == {"BrandNewPayer"}
    assert _homeless_trigger_fields(schema) == {"brand_new_field"}


def test_the_condition_tables_name_phase_conditions():
    """No table names a condition phase does not write (a stale row)."""
    written = _tagged(
        "condition", "conditions", "per_player_condition", "activation_restrictions"
    )
    rows = (
        set(tm.CONDITION_GROUPS)
        | tm.MODE_AS_ENTERED
        | set(tm.NOT_TERMS_CONDITIONS)
        | set(tm.UNPLACED_CONDITIONS)
    )
    assert rows - written == set()


def test_every_quantity_a_condition_compares_has_a_group():
    """A ``QuantityComparison`` / ``QuantityCheck`` asks what its quantity
    counts: each ``qty`` phase writes has a group."""
    missing = _homeless_quantities(_schema())
    assert not missing, f"quantities with no group: {sorted(missing)}"


def test_every_restriction_condition_is_phase_s():
    assert _tagged("activation_restrictions") >= tm.RESTRICTION_CONDITIONS


def test_every_cost_leaf_has_a_payment():
    """Each cost leaf phase writes says what it gives up (``Payment.what``) or
    is a leaf the record cannot place, with its reason."""
    missing = _homeless_cost_leaves(_schema())
    assert not missing, f"cost leaves with no payment: {sorted(missing)}"


def _snapshot_trees():
    for rec in snapshot_records():
        yield from trees_for(test_card(rec["name"]))


#: (card, the cost leaf's key, what it gives up, its supply, its pool, its
#: count), each read from the card's oracle text against the count-once
#: whitelist's rows (ADR-0070: mana, a tap of the card, loyalty, the card's
#: own sacrifice, a plain creature capped by your creatures, and a supply it
#: caps the uses by — the graveyard, spare cards, lands, life, untapped
#: creatures; anything else unmeasured).
SUPPLY_CASES = [
    # "Sacrifice a land: …": lands, the board's supply
    (
        "Spitting Spider",
        K("ability", 0, ("costs", 0, 0)),
        "land",
        "measured",
        "lands",
        1,
    ),
    # "Sacrifice this creature: …": the card itself
    (
        "Benevolent Bodyguard",
        K("ability", 0, ("costs", 0, 0)),
        "the_card",
        "measured",
        "",
        1,
    ),
    # "Sacrifice a creature: Add {C}{C}.": a plain creature
    (
        "Ashnod's Altar",
        K("ability", 0, ("costs", 0, 0)),
        "plain_creature",
        "measured",
        "",
        1,
    ),
    # "As an additional cost to cast this spell, sacrifice a creature."
    (
        "Bone Splinters",
        K("ability", 0, ("costs", 0, 0)),
        "plain_creature",
        "measured",
        "",
        1,
    ),
    # "{2}, Sacrifice two Humans: …": a sacrifice that names a type
    (
        "General Kudro of Drannith",
        K("ability", 0, ("costs", 0, 1)),
        "named_sacrifice",
        "unmeasured",
        "",
        2,
    ),
    # "Sacrifice another permanent: Attach this Aura …"
    (
        "Bound by Moonsilver",
        K("ability", 0, ("costs", 0, 0)),
        "named_sacrifice",
        "unmeasured",
        "",
        1,
    ),
    # "Return three lands you control to their owner's hand: …"
    (
        "Pearl Lake Ancient",
        K("ability", 0, ("costs", 0, 0)),
        "return",
        "unmeasured",
        "",
        3,
    ),
    # "{T}, Pay fifty {E}: Draw seven cards."
    (
        "Aetherflux Conduit",
        K("ability", 0, ("costs", 0, 1)),
        "energy",
        "unmeasured",
        "",
        50,
    ),
    # "Tap three untapped Elves you control: Add {G}{G}{G}."
    (
        "Heritage Druid",
        K("ability", 0, ("costs", 0, 0)),
        "other_permanents_tapped",
        "unmeasured",
        "",
        3,
    ),
]


@pytest.mark.parametrize(
    ("name", "key", "what", "supply", "pool", "count"), SUPPLY_CASES
)
def test_a_payment_s_supply_is_the_count_once_whitelist_s(
    name, key, what, supply, pool, count
):
    """A cost leaf's payment says what it gives up, the count-once
    whitelist's standing for it and the supply it caps the uses by: literal
    expectations on named real cards, never the whitelist compared with
    itself."""
    tree = trees_for(test_card(name))[0]
    payment = tm.terms(tree).payments[key._replace(face=tree.name)]
    assert (payment.what, payment.supply, payment.pool, payment.count) == (
        what,
        supply,
        pool,
        count,
    )
    assert payment.pool in {*supplies.SUPPLIES, ""}


def test_a_keyword_s_payment_is_its_leaf_or_unread():
    """A keyword's record gives up the cost leaves phase writes for it where
    it writes one (one payment, the whitelist's standing: Encore's exile of
    the card is measured, as the leaf is), else a payment of its own with no
    leaf for the whitelist to read: unread, never unmeasured (exploit gives
    up a creature, blitz pays mana: supplies the board measures), with what
    it gives up by its rule in ``terms.UNREAD_KEYWORD_PAYMENTS``. "unread"
    is no other payment's standing. No supply is stated by hand."""
    by_keyword: dict[str, set[str]] = {}
    for tree in _snapshot_trees():
        tt = tm.terms(tree)
        for key, record in tt.items():
            if record.role != "keyword":
                continue
            for paid in record.gives_up:
                payment = tt.payments[paid]
                if paid.origin == "keyword":
                    assert payment.supply == "unread", (tree.name, key)
                    assert key.path[0] in tm.UNREAD_KEYWORD_PAYMENTS, key
                    by_keyword.setdefault(key.path[0], set()).add("own")
                else:
                    assert paid.path[:1] == ("costs",)
                    by_keyword.setdefault(key.path[0], set()).add("leaf")
        for key, payment in tt.payments.items():
            if payment.supply == "unread":
                assert key.origin == "keyword", (tree.name, key)
    assert by_keyword["Encore"] == {"leaf"}
    assert by_keyword["Exploit"] == {"own"}
    assert by_keyword["Blitz"] == {"own"}


def test_the_supply_standings_are_closed():
    """The roster of a payment's standings (``terms.Supply``): measured,
    unmeasured and unread, a new one fails here; and the keywords whose own
    payment is unread are keywords whose rule gives something up, each with
    its rule quoted."""
    import typing

    assert set(typing.get_args(tm.Supply)) == {"measured", "unmeasured", "unread"}
    paying = {k for k, row in tm.KEYWORD_TERMS.items() if row[2]} | {
        keyword for keyword, _what in tm.KEYWORD_ACTION_EVENTS.values()
    }
    assert set(tm.UNREAD_KEYWORD_PAYMENTS) <= paying
    for keyword, rule in tm.UNREAD_KEYWORD_PAYMENTS.items():
        assert rule.startswith("CR 70"), keyword


def test_every_wrapper_field_is_classified():
    """Each field phase writes on an ability wrapper (a spell or ability, a
    clause, a mode, a branch, a granted definition) is a term of the record or
    a stated reason it is none (``decline`` and ``on_decline`` were once
    fields no walk knew)."""
    fields = _struct_fields(
        "abilities",
        "sub_ability",
        "execute",
        "else_ability",
        "mode_abilities",
        "branches",
        "per_choice_effect",
        "effect",
        "chosen_pile_effect",
        "unchosen_pile_effect",
        "decline",
        "on_decline",
        "replacement_effect",
        "win_effect",
        "lose_effect",
        "ability",
        "definition",
    )
    assert not fields - set(tm.WRAPPER_FIELDS)


def test_every_trigger_field_is_classified():
    assert not _homeless_trigger_fields(_schema())


def test_every_replacement_field_is_classified():
    fields = _struct_fields("replacements", "replacement")
    assert not fields - set(tm.REPLACEMENT_FIELDS)


def test_every_player_who_decides_is_read_by_the_shared_read():
    """A payer of an "unless", a named player who may, another player who
    chooses the target: who decides is the shared player read's
    (``reads.instruction_player``), so each phase reference is one that read
    names, or one it leaves without a side (``terms.UNSIDED_PLAYERS``, with
    why). A new phase player reference fails here."""
    missing = _homeless_players(_schema())
    assert not missing, f"player references with no reading: {sorted(missing)}"


def test_every_outcome_container_is_classified():
    """Each effect phase writes with exclusive outcomes or a choice among
    branches (the shared walk's branch lists and coin flips) has a place, and
    so does each vote's and mode's selection, tie and voters."""
    from mtg_utils._card_ir.branches import BRANCH_LISTS
    from mtg_utils._card_ir.crosswalk.reads import FLIP_COIN_TAGS

    containers = {*BRANCH_LISTS, *FLIP_COIN_TAGS, "SeparateIntoPiles"}
    assert containers <= set(EFFECT_VARIANTS)
    assert containers <= set(tm.OUTCOME_CONTAINERS)
    selectors = _tagged("selection", "tally_mode", "tie", "voter_scope")
    assert not selectors - set(tm.OUTCOME_SELECTORS)


def test_the_numbers_own_conditions_name_their_sites():
    """The conditions the per-card numbers make from link facts, not from
    the tree (the design check's change 9), are listed beside the record,
    each at a function that exists."""
    import importlib

    assert {"x-targets", "later", "declined"} <= set(tm.NUMBERS_OWN_CONDITIONS)
    for name, row in tm.NUMBERS_OWN_CONDITIONS.items():
        module, function = row.site.rsplit(".", 1)
        loaded = importlib.import_module(f"mtg_utils._analysis.links.{module}")
        assert callable(getattr(loaded, function, None)), (name, row.site)
        assert row.fact
        assert row.asks


# ── coverage ───────────────────────────────────────────────────────────────────

#: Where a raw feature of the scout's census goes (``raw-shapes.txt``, its
#: third column): a record field, ``unplaced``, ``use fact`` (how often and
#: when: the design check's change 2), ``excluded`` (a field the check dropped
#: until a number reads it, change 6) or ``not terms`` (a role, an actor, the
#: trigger's event).
_LEAF = re.compile(r"QuantityC\w+\[\w+\]|EffectOutcome\[[^\]]*\]|[A-Za-z_]+")
_COMBINATORS = {"Not", "And", "Or", "Instead", "Req", "before"}


def _leaf_place(leaf: str) -> str | None:
    if leaf.startswith("QuantityC"):
        qty = leaf.split("[", 1)[1].rstrip("]")
        known = qty in tm.QUANTITY_GROUPS or qty in tm.QUANTITY_COMBINATORS
        return "conditions" if known else None
    if leaf.startswith("EffectOutcome["):
        signal = leaf[len("EffectOutcome[") : -1]
        if signal == "OptionalEffectPerformed":
            return "after"
        return "conditions"
    if leaf == "WhenYouDo":
        return "after"
    if leaf in tm.MODE_AS_ENTERED:
        return "choice"
    if leaf == "EventOutcomeWon":
        return "outcome"
    if leaf in tm.NOT_TERMS_CONDITIONS:
        return "use fact"
    if leaf in tm.UNPLACED_CONDITIONS:
        return "unplaced"
    if leaf in tm.CONDITION_GROUPS:
        return "conditions"
    return None


def _condition_place(sig: str) -> str | None:
    """Every leaf of a condition signature has a place, or ``None``."""
    sig = sig.split("[before:", maxsplit=1)[0]
    leaves = [t for t in _LEAF.findall(sig) if t not in _COMBINATORS]
    if leaves and all(_leaf_place(leaf) is not None for leaf in leaves):
        return _leaf_place(leaves[0])
    return None


_PREFIX_PLACES = {
    "role": "not terms",
    "W.player_scope~": "not terms",
    "T.constraint~": "use fact",
    "in:CreateDelayedTrigger.effect": "use fact",
    "in:CreateDrawReplacement.replacement_effect": "use fact",
    "in:RollDie.results": "outcome",
    "in:FlipCoins.": "outcome",
    "in:Vote.per_choice_effect": "outcome",
    "in:mode[Random": "outcome",
    "in:mode[chosen": "choice",
    "in:ChooseOneOf.branches": "choice",
    "in:SeparateIntoPiles.": "decides",
    "in:?.else_ability": "outcome",
    "in:?.UNWALKED:mode.decline": "decides",
    "in:RevealFromHand.UNWALKED:on_decline": "decides",
    "W.player_scope[ControlsCount]": "conditions",
    "W.optional": "decides",
    "W.optional_player": "decides",
    "W.unless_pay": "decides",
    "T.unless_pay": "decides",
    "T.optional": "decides",
    "R.mode": "decides",
    "E.optional": "decides",
    "E.on_decline": "decides",
    "carried-optional": "decides",
    "W.target_chooser": "unplaced",
    "W.repeat_for": "use fact",
    "W.repeat_until": "use fact",
    "W.starting_with": "not terms",
    "W.instruction_join": "not terms",
    "W.distribute": "not terms",
    "W.has_else": "outcome",
    "W.sibling_condition": "not terms",
    "W.multi_target_min0": "excluded",
    "W.optional_targeting": "excluded",
    "E.up_to": "decides",
    "E.is:PayCost": "gives_up",
    "E.is:FlipCoins": "outcome",
    "E.is:RollDie": "outcome",
    "E.is:Vote": "outcome",
    "E.is:ChooseOneOf": "choice",
    "E.is:Clash": "outcome",
    "cost:": "gives_up",
    "spellcost:": "gives_up",
    "costword:": "gives_up",
    "spend:": "gives_up",
    "card:modal": "choice",
    "card:cast_condition": "conditions",
    "unread:": "conditions",
}
#: The trigger's own event fields (a result trigger is the event, not terms).
_TRIGGER_EVENT = {
    f"T.{name}"
    for name, place in tm.TRIGGER_FIELDS.items()
    if place.startswith("not terms")
}
_CONDITION_PREFIXES = (
    "W.cond:",
    "T.cond:",
    "S.cond:",
    "R.cond:",
    "A.cond:",
    "carried:",
    "carried-else:",
)


def raw_feature_place(feature: str) -> str | None:
    """Where one raw feature of the scout's census goes, or ``None``."""
    for prefix in _CONDITION_PREFIXES:
        if feature.startswith(prefix):
            return _condition_place(feature[len(prefix) :])
    if feature in _TRIGGER_EVENT:
        return "not terms"
    if feature.startswith("act:"):
        rest = feature[len("act:") :]
        if rest.startswith("Req("):
            return _condition_place(rest)
        if rest in tm.RESTRICTION_CONDITIONS:
            return "conditions"
        return "use fact"  # a timing or count limit (CR 602.5b)
    if feature.startswith("E.is:"):
        return _PREFIX_PLACES.get(feature)
    for prefix, place in _PREFIX_PLACES.items():
        if feature.startswith(prefix):
            return place
    return None


def test_every_raw_gating_feature_has_a_place():
    """Each raw feature the scout's census found on an instruction (1,006,
    regenerated at this slice's base: ``terms_raw_features.json``) goes to a
    record field, to ``unplaced``, or is a use fact, an excluded field or no
    term, by the record's own tables: a new condition leaf, quantity or cost
    kind fails here."""
    features = json.loads((FIXTURES / "terms_raw_features.json").read_text())[
        "features"
    ]
    assert len(features) > 900
    homeless = [f for f in features if raw_feature_place(f) is None]
    assert not homeless, f"raw features with no place: {homeless}"


class _Hook:
    """Ties each link to the node it was built from: the constructing frame's
    node (the census hook, ``impact/terms-1/linkhook.py``)."""

    KEYS = ("node", "token", "leaf", "effect", "sdef", "static", "definition")
    STOP = frozenset({"death_links", "_tree_links", "_held_links"})
    LINKS = (deaths.DeathLink, draws.DrawLink, mana.ManaLink, bodies.BodyLink)

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        for cls in self.LINKS:
            monkeypatch.setattr(cls, "__init__", self._wrap(cls.__init__))

    @staticmethod
    def node(link: object) -> object:
        return getattr(link, "__dict__", {}).get("_terms_node")

    @staticmethod
    def _tie(link: object, node: object) -> None:
        object.__setattr__(link, "_terms_node", node)

    def _wrap(self, orig):
        hook = self

        def __init__(link, *a, **k):  # noqa: N807
            orig(link, *a, **k)
            frame = sys._getframe(1)
            depth = 0
            while frame is not None and depth < 12:
                depth += 1
                if frame.f_code.co_filename.endswith("dataclasses.py"):
                    src = frame.f_locals.get("obj")
                    if src is not link and hook.node(src) is not None:
                        hook._tie(link, hook.node(src))
                        return
                    frame = frame.f_back
                    continue
                if depth >= 2 and frame.f_code.co_name in hook.STOP:
                    return
                for key in hook.KEYS:
                    value = frame.f_locals.get(key)
                    if isinstance(value, TypedMirrorNode):
                        hook._tie(link, value)
                        return
                cnode = frame.f_locals.get("cnode")
                if isinstance(getattr(cnode, "node", None), TypedMirrorNode):
                    hook._tie(link, cnode.node)
                    return
                frame = frame.f_back

        return __init__


def _keyword_key(tree, link) -> TermsKey | None:
    ability = getattr(link, "ability", "") or ""
    names = [getattr(link, "verb", "")]
    if "|kw:" in ability:
        names.insert(0, ability.split("|kw:")[-1])
    if "|granted:" in ability:
        names.insert(0, ability.split("|granted:")[-1])
    if ability.endswith("|saga"):
        names.insert(0, "Saga")
    tt = tm.terms(tree)
    for name in names:
        for key in (tm.keyword_key(tree, name), tm.rule_key(tree, name)):
            if key in tt:
                return key
    return None


def test_every_link_and_wait_has_a_record(monkeypatch):
    """Every link the four families make on the testkit's cards, and every
    wait, has a record at its key (a card-draw link reads its facts there,
    and ``draws`` raises where there is none): the node it was built from belongs to a
    record (``TreeTerms.key_of``), or, a keyword's or a rule's link with no
    node, the keyword's or the rule's record. The record covers every root the
    link modules walk (granted definitions and triggers, tokens' and
    emblems' abilities, delayed bodies)."""
    hook = _Hook(monkeypatch)
    missing: list[str] = []
    links = waits = 0
    for rec in snapshot_records():
        card = test_card(rec["name"])
        for tree in trees_for(card):
            tt = tm.terms(tree)
            made = [
                *deaths.death_links(tree, leaves=True),
                *draws._tree_links(tree),
                *mana._held_links(tree),
            ]
            for link in made:
                links += 1
                node = hook.node(link)
                key = tt.key_of(node) if node is not None else None
                if key is None and node is None:
                    key = _keyword_key(tree, link)
                if key is None or key not in tt:
                    missing.append(f"{tree.name}: {type(link).__name__} {link.verb}")
            for unit in tree.units:
                if deaths.unit_death_waits(tree, unit) or deaths.unit_leave_waits(
                    tree, unit
                ):
                    waits += 1
                    if TermsKey(tree.name, unit.origin, unit.index, ()) not in tt:
                        missing.append(f"{tree.name}: wait of {unit.origin}")
        for link in bodies.card_body_links.__wrapped__(card):
            links += 1
            node = hook.node(link)
            if not any(t.key_of(node) for t in map(tm.terms, trees_for(card))):
                missing.append(f"{card['name']}: BodyLink")
    assert links > 5000
    assert waits > 300
    assert not missing, missing[:40]


#: (card, family, the link's verb) -> the key of the record each such link is
#: built from, exactly (its node's own record, no walk up), from the card's
#: oracle text: the instruction that makes it happen.
NAMED_LINKS = {
    # "you may sacrifice another creature. When you do, Ziatora deals damage
    # … and you create three Treasure tokens."
    ("Ziatora, the Incinerator", "death", "Sacrifice"): K(
        "trigger", 0, ("execute", "effect")
    ),
    ("Ziatora, the Incinerator", "death", "DealDamage"): K(
        "trigger", 0, ("execute", "sub_ability", "effect")
    ),
    ("Ziatora, the Incinerator", "mana", "Treasure"): K(
        "trigger", 0, ("execute", "sub_ability", "sub_ability", "effect")
    ),
    # "you may draw a card unless that player pays {1}"
    ("Rhystic Study", "draw", "Draw"): K("trigger", 0, ("execute", "effect")),
    # "Tap three untapped Elves you control: Add {G}{G}{G}."
    ("Heritage Druid", "mana", "Mana"): K("ability", 0, ("effect",)),
    # "… deals 3 damage to target creature unless …"
    ("Blazing Salvo", "death", "DealDamage"): K("ability", 0, ("effect",)),
    # "you may sacrifice a land. If you do, search your library …"
    ("Springbloom Druid", "death", "Sacrifice"): K("trigger", 0, ("execute", "effect")),
    ("Springbloom Druid", "mana", "SearchLibrary"): K(
        "trigger", 0, ("execute", "sub_ability", "effect")
    ),
    # "Encore {6}{W}{W}": the keyword's record, no node
    ("Angel of Indemnity", "death", "Encore"): K("keyword", -1, ("Encore",)),
}


def test_named_links_have_their_records(monkeypatch):
    """Each link of a named real card is tied to the record of the
    instruction its text makes it from, exactly (literal keys, from the
    oracle text), and each death or leave wait to its trigger's record."""
    hook = _Hook(monkeypatch)
    found: dict[tuple[str, str, str], set[TermsKey]] = {}
    for name in {card for card, _family, _verb in NAMED_LINKS}:
        tree = trees_for(test_card(name))[0]
        tt = tm.terms(tree)
        families = (
            ("death", deaths.death_links(tree, leaves=True)),
            ("draw", draws._tree_links(tree)),
            ("mana", mana._held_links(tree)),
        )
        for family, links in families:
            for link in links:
                node = hook.node(link)
                key = (
                    tt._index.get(id(node))
                    if node is not None
                    else _keyword_key(tree, link)
                )
                assert key in tt, (name, family, link.verb)
                found.setdefault((name, family, link.verb), set()).add(_faceless(key))
    for wanted, key in NAMED_LINKS.items():
        assert found.get(wanted) == {key}, wanted
    # "Whenever this creature or another creature you control dies, each
    # opponent loses 1 life": the wait is the trigger's, its own record
    tree = trees_for(test_card("Zulaport Cutthroat"))[0]
    (unit,) = [u for u in tree.units if deaths.unit_death_waits(tree, u)]
    record = tm.terms(tree)[TermsKey(tree.name, unit.origin, unit.index, ())]
    assert (unit.origin, unit.index, record.role) == ("trigger", 0, "ability")


# ── positional, and read by nothing ──────────────────────────────────────────


def test_records_are_keyed_by_position_not_identity():
    """Two separate loads of a card (new node objects) give the same keys and
    records: no key is an ``id()``."""
    from mtg_utils._card_ir.trees import build_trees
    from mtg_utils.testkit import test_phase_records

    for name in ("Springbloom Druid", "Tyrant's Choice", "Godless Shrine"):
        card = test_card(name)
        again = build_trees(card["oracle_id"], test_phase_records(name))
        first = trees_for(card)
        assert [dict(tm.terms(t)) for t in first] == [dict(tm.terms(t)) for t in again]
        assert [dict(tm.terms(t).payments) for t in first] == [
            dict(tm.terms(t).payments) for t in again
        ]
        for tt in map(tm.terms, again):
            for key in tt:
                assert all(isinstance(p, (str, int)) for p in key.path)


# invariant: no number reads the record but through a reader
def test_the_link_families_read_the_record():
    """In slices 2 to 5 the card-draw, mana, leave and body links read the
    record (``links.draws``, ``links.mana``, ``links.deaths`` and
    ``links.bodies``, each through ``links.legacy``), and the life and
    counter, enter, graveyard, cost, protection and boost links (``links.life``,
    ``links.countering``, ``links.enters``, ``links.graveyard_moves``,
    ``links.cost_changes``, ``links.protection``: a protection's open
    conditions; ``links.taps``: a tap's who-decides and conditions; ``links.boosts``: a placement's record facts) read it as it is,
    with no departure table; no other module imports it. By the import graph
    (module-level and lazy imports, type-checking ones too), the numbers
    (``impact``, ``mana_impact``, ``draw_impact``) and ``labels`` reach
    ``terms`` and ``legacy`` only through those twelve (``legacy`` is the thirteenth reader), and so does everything that reads a leave or body
    link (``need_reads``, the lanes over ``labels``, the card reads). The
    tree store's key (``_card_ir.trees``' import closure) holds none of
    it."""
    from mtg_utils._import_closure import (
        _imported_mtg_modules,
        _module_file,
        _parse_mtg_imports,
        source_files,
    )

    src = Path(tm.__file__).parents[2]
    readers = {
        str(path.relative_to(src))
        for path in src.rglob("*.py")
        if "mtg_utils._analysis.links.terms"
        in _parse_mtg_imports(path.read_bytes(), str(path))
    }
    assert readers == {
        "_analysis/links/back_face.py",  # the condition a card turns under
        "_analysis/links/bodies.py",
        "_analysis/links/boosts.py",
        "_analysis/links/cost_changes.py",
        "_analysis/links/countering.py",
        "_analysis/links/deaths.py",
        "_analysis/links/draws.py",
        "_analysis/links/effect_events.py",  # the instruction its event is done to
        "_analysis/links/enters.py",
        "_analysis/links/gates.py",  # how often what a line waits for holds
        "_analysis/links/holds.py",  # what a condition asks, in one vocabulary
        "_analysis/links/how_often.py",  # "when it enters": the leaves of an "if"
        "_analysis/links/graveyard_moves.py",
        "_analysis/links/legacy.py",
        "_analysis/links/locks.py",  # the other arm of an Aura's "otherwise"
        "_analysis/links/life.py",
        "_analysis/links/mana.py",
        "_analysis/links/prices.py",  # every price a line asks
        "_analysis/links/protection.py",
        "_analysis/links/taps.py",
    }

    links = "mtg_utils._analysis.links"
    stops = {
        _module_file(f"{links}.{family}")
        for family in (
            "back_face",
            "deaths",
            "draws",
            "mana",
            "bodies",
            "life",
            "countering",
            "enters",
            "graveyard_moves",
            "cost_changes",
            "protection",
            "boosts",
            # a reader too, reached since the token count asks how many of a kind
            "taps",
            # what a line waits for, asked by every number (wave1-mends)
            "gates",
            # the event a card's own lines feed, asked by every number (shapes-2)
            "fed",
            # a card's own return, asked by the price it is bought with (shapes-2)
            # what a condition asks and how often it holds: the one reader
            "gates",
            "holds",
            "how_often",
            "arriving_bodies",
            # how often a hideaway's card is played, asked by the free cast's saving
            "effect_events_impact",
            # its links, a reader too: the instruction an event is done to
            "effect_events",
            # the turn a save is cast on, asked by the counter beside it
            "save_impact",
            # what a card's own lines give up of the tokens it makes, asked by the mana
            # they would make (open-top-3b)
            "paid",
            # an Aura's other arm, a lock, asked by the boost it gives way to: the
            # links and their number, whose record reads are the tap number's
            "locks",
            "lock_impact",
            # what a token leaves behind as it dies, asked by the token count
            "token_body_impact",
            # every price a line asks, a family of the registry (prices-1)
            "prices",
            # how a counted card's casts are shared out between its two castings,
            # asked by the board every number is handed (``ways``)
            "face_down",
        )
    }

    def reached_past_readers(root: str) -> set[str]:
        seen, queue, files = {root}, [root], set()
        while queue:
            path = _module_file(queue.pop())
            if path is None or path in stops:
                continue
            files.add(path.name)
            read = _imported_mtg_modules(path)
            for dep in read[1] if read else ():
                if dep not in seen:
                    seen.add(dep)
                    queue.append(dep)
        return files

    for module in ("impact", "mana_impact", "draw_impact", "labels"):
        reached = reached_past_readers(f"{links}.{module}")
        assert "terms.py" not in reached, module
        assert "legacy.py" not in reached, module
    closure = {p.name for p in source_files("mtg_utils._card_ir.trees")}
    assert "terms.py" not in closure
    assert "legacy.py" not in closure


def test_the_record_imports_no_link_module():
    """The record imports none of the link modules it will be read by (no
    cycle once one reads it): the count-once whitelist it shares with the
    removal links lives in ``links.supplies``."""
    import ast

    source = Path(tm.__file__).read_text()
    imported: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported |= {f"{node.module}.{alias.name}" for alias in node.names}
        elif isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
    links = "mtg_utils._analysis.links"
    readers = {
        "deaths",
        "draws",
        "mana",
        "bodies",
        "life",
        "countering",
        "enters",
        "graveyard_moves",
        "impact",
        "draw_impact",
        "mana_impact",
    }
    assert not {f"{links}.{m}" for m in readers} & imported
    assert f"{links}.supplies" in imported


# ── golden records ─────────────────────────────────────────────────────────────


#: (card, the instruction's key, its whole record, the payments it refers
#: to): each worked from the card's oracle text (``scryfall-lookup``) and the
#: parse. Read each as a sentence of the card's text.
GOLDEN = [
    (
        "Ziatora, the Incinerator",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="when_did",
                waits_on="action",
                what=("plain_creature",),
                supply=("measured",),
                decider="you",
            ),
        ),
        {
            K("trigger", 0, ("execute", "effect")): Payment(
                what="plain_creature",
                when="resolution",
                supply="measured",
                count=1,
                surface="optional",
                leaf="Sacrifice",
                pool="",
            )
        },
    ),
    (
        "Thomil, the Destroyer",
        K("ability", 1, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 1, ()),
            after=After(
                on=K("ability", 1, ("effect",)),
                relation="did",
                waits_on="action",
                what=("plain_creature",),
                supply=("measured",),
                decider="you",
            ),
        ),
        {
            K("ability", 1, ("effect",)): Payment(
                what="plain_creature",
                when="resolution",
                supply="measured",
                count=1,
                surface="optional",
                leaf="Sacrifice",
                pool="",
            ),
        },
    ),
    (
        "Springbloom Druid",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="action",
                what=("land",),
                supply=("measured",),
                decider="you",
            ),
        ),
        {
            K("trigger", 0, ("execute", "effect")): Payment(
                what="land",
                when="resolution",
                supply="measured",
                count=1,
                surface="optional",
                leaf="Sacrifice",
                pool="lands",
            )
        },
    ),
    (
        "Buzzard-Wasp Colony",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="action",
                what=("named_sacrifice",),
                supply=("unmeasured",),
                decider="you",
            ),
        ),
        {
            K("trigger", 0, ("execute", "effect")): Payment(
                what="named_sacrifice",
                when="resolution",
                supply="unmeasured",
                count=1,
                surface="optional",
                leaf="Sacrifice",
                pool="",
            )
        },
    ),
    (
        "Selfcraft Mechan",
        K("trigger", 0, ("execute", "sub_ability", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="when_did",
                waits_on="action",
                what=("named_sacrifice",),
                supply=("unmeasured",),
                decider="you",
            ),
        ),
        {
            K("trigger", 0, ("execute", "effect")): Payment(
                what="named_sacrifice",
                when="resolution",
                supply="unmeasured",
                count=1,
                surface="optional",
                leaf="Sacrifice",
                pool="",
            )
        },
    ),
    (
        "Magmasaur",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did_not",
                waits_on="action",
                what=("own_counters",),
                supply=("measured",),
                decider="you",
            ),
            outcome=(
                Outcome(
                    group=K("trigger", 0, ("execute", "sub_ability")),
                    kind="if_not",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=True,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {
            K("trigger", 0, ("execute", "effect")): Payment(
                what="own_counters",
                when="resolution",
                supply="measured",
                count=1,
                surface="optional",
                leaf="RemoveCounter",
                pool="",
                # "This creature enters with five +1/+1 counters on it.": five
                # uses, one counter each (costs part two)
                uses=5,
            )
        },
    ),
    (
        "Petals of Insight",
        K("ability", 0, ("sub_ability", "sub_ability", "else_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            after=After(
                on=K("ability", 0, ("sub_ability", "effect")),
                relation="otherwise_of",
                waits_on="free_option",
                what=(),
                supply=(),
                decider="you",
            ),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("sub_ability", "sub_ability")),
                    kind="otherwise",
                    arm="rest",
                    arms=2,
                    share=None,
                    times=1,
                    own=True,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {},
    ),
    (
        "Delayed Blast Fireball",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            conditions=(
                Condition(
                    asks="paid_or_cast",
                    leaf="Instead(WasCast)",
                    whose="yours",
                    placed="clause",
                    settled="open",
                ),
            ),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("sub_ability",)),
                    kind="instead",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=True,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {},
    ),
    (
        "Plea for Power",
        K("ability", 0, ("effect", "per_choice_effect", 1, "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("effect",)),
                    kind="vote",
                    arm="1",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="each_player",
                    tie_rule="arm",
                    tie_arm="1",
                    settled_by="vote",
                ),
            ),
        ),
        {},
    ),
    (
        "Magister of Worth",
        K("trigger", 0, ("execute", "effect", "per_choice_effect", 1, "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            outcome=(
                Outcome(
                    group=K("trigger", 0, ("execute", "effect")),
                    kind="vote",
                    arm="1",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="each_player",
                    tie_rule="arm",
                    tie_arm="1",
                    settled_by="vote",
                ),
            ),
        ),
        {},
    ),
    (
        "Tell Me What You See",
        # the life loss (and the surveil after it), the other arm of the draw's
        K("trigger", 0, ("execute", "sub_ability", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did_not",
                waits_on="free_option",
                what=(),
                supply=(),
                decider="another",
            ),
            outcome=(
                Outcome(
                    group=K("trigger", 0, ("execute", "sub_ability", "sub_ability")),
                    kind="if_not",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=True,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {},
    ),
    (
        "Blazing Salvo",
        K("ability", 0, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            decides=(
                Decider(
                    who="target_controller",
                    how="unless",
                    arm="declined",
                    carried=False,
                    written="unless_instruction",
                    aligned=True,
                ),
            ),
        ),
        {},
    ),
    (
        "Frontier Siege",
        K("trigger", 1, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 1, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                ),
            ),
            choice=(Choice(kind="mode_as_entered", chooser="you"),),
        ),
        {},
    ),
    (
        "General Kudro of Drannith",
        K("ability", 0, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            gives_up=(
                K("ability", 0, ("costs", 0, 0)),
                K("ability", 0, ("costs", 0, 1)),
            ),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="mana",
                when="activation",
                supply="measured",
                count=None,
                surface="mandatory",
                leaf="Mana",
                pool="",
            ),
            K("ability", 0, ("costs", 0, 1)): Payment(
                what="named_sacrifice",
                when="activation",
                supply="unmeasured",
                count=2,
                surface="mandatory",
                leaf="Sacrifice",
                pool="",
            ),
        },
    ),
    (
        "Aetherflux Conduit",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                ),
            ),
            gives_up=(
                K("ability", 0, ("costs", 0, 0)),
                K("ability", 0, ("costs", 0, 1)),
            ),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="tap_self",
                when="activation",
                supply="measured",
                count=None,
                surface="mandatory",
                leaf="Tap",
                pool="",
            ),
            K("ability", 0, ("costs", 0, 1)): Payment(
                what="energy",
                when="activation",
                supply="unmeasured",
                count=50,
                surface="mandatory",
                leaf="PayEnergy",
                pool="",
            ),
        },
    ),
    (
        "Conqueror's Pledge",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            gives_up=(K("ability", 0, ("costs", 0, 0)),),
            conditions=(
                Condition(
                    asks="paid_or_cast",
                    leaf="AdditionalCostPaidInstead",
                    whose="yours",
                    placed="clause",
                    settled="open",
                ),
            ),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("sub_ability",)),
                    kind="instead",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=True,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="mana",
                when="cast",
                supply="measured",
                count=None,
                surface="optional",
                leaf="Mana",
                pool="",
            )
        },
    ),
    (
        "Georgiou, Terran Emperor",
        K("trigger", 0, ("execute", "sub_ability", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            conditions=(
                Condition(
                    asks="your_resources",
                    leaf="QuantityCheck[LifeTotal]",
                    whose="game",
                    placed="clause",
                    settled="open",
                ),
            ),
        ),
        {},
    ),
    (
        "Stillness in Motion",
        K("trigger", 0, ("execute", "sub_ability", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            conditions=(
                Condition(
                    asks="your_resources",
                    leaf="QuantityCheck[ZoneCardCount]",
                    whose="game",
                    placed="carried",
                    settled="open",
                ),
            ),
        ),
        {},
    ),
    # "Surveil 3 if you have no cards in hand. Then draw three cards." The
    # draw is a new sentence: not under the surveil's condition.
    (
        "Plan the Heist",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(role="instruction", ability=K("ability", 0, ())),
        {},
    ),
    (
        "Pillar Tombs of Aku",
        K("trigger", 0, ("execute", "sub_ability", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did_not",
                waits_on="free_option",
                what=(),
                supply=(),
                decider="each_player",
                aligned=False,
            ),
            outcome=(
                Outcome(
                    group=K("trigger", 0, ("execute", "sub_ability")),
                    kind="if_not",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {},
    ),
    (
        "Aerie Worshippers",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="payment",
                what=("mana",),
                supply=("measured",),
                decider="you",
            ),
        ),
        {},
    ),
    (
        "Angelic Purge",
        K("ability", 0, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            gives_up=(K("ability", 0, ("costs", 0, 0)),),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="named_sacrifice",
                when="cast",
                supply="unmeasured",
                count=1,
                surface="mandatory",
                leaf="Sacrifice",
                pool="",
            )
        },
    ),
    (
        "Fling",
        K("ability", 0, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            gives_up=(K("ability", 0, ("costs", 0, 0)),),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="plain_creature",
                when="cast",
                supply="measured",
                count=1,
                surface="mandatory",
                leaf="Sacrifice",
                pool="",
            )
        },
    ),
    (
        "Cavalier of Night",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="when_did",
                waits_on="action",
                what=("plain_creature",),
                supply=("measured",),
                decider="you",
            ),
        ),
        {
            K("trigger", 0, ("execute", "effect")): Payment(
                what="plain_creature",
                when="resolution",
                supply="measured",
                count=1,
                surface="optional",
                leaf="Sacrifice",
                pool="",
            )
        },
    ),
    (
        "Abomination of Gudul",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                ),
            ),
        ),
        {},
    ),
    (
        "Arch of Orazca",
        K("ability", 1, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 1, ()),
            gives_up=(
                K("ability", 1, ("costs", 0, 0)),
                K("ability", 1, ("costs", 0, 1)),
            ),
            conditions=(
                Condition(
                    asks="your_resources",
                    leaf="HasCityBlessing",
                    whose="game",
                    placed="restriction",
                    settled="open",
                ),
            ),
        ),
        {
            K("ability", 1, ("costs", 0, 0)): Payment(
                what="mana",
                when="activation",
                supply="measured",
                count=None,
                surface="mandatory",
                leaf="Mana",
                pool="",
            ),
            K("ability", 1, ("costs", 0, 1)): Payment(
                what="tap_self",
                when="activation",
                supply="measured",
                count=None,
                surface="mandatory",
                leaf="Tap",
                pool="",
            ),
        },
    ),
    (
        "Cabal Ritual",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            conditions=(
                Condition(
                    asks="your_resources",
                    leaf="Instead(QuantityCheck[GraveyardSize])",
                    whose="game",
                    placed="clause",
                    settled="open",
                ),
            ),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("sub_ability",)),
                    kind="instead",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {},
    ),
    (
        "Domri Rade",
        K("ability", 0, ("sub_ability", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            decides=(
                Decider(
                    who="you", how="may", arm="taken", carried=True, written="carried"
                ),
            ),
            conditions=(
                Condition(
                    asks="random_or_revealed",
                    leaf="RevealedHasCardType",
                    whose="game",
                    placed="carried",
                    settled="open",
                ),
            ),
        ),
        {},
    ),
    (
        "The First Eruption",
        K("trigger", 2, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 2, ()),
            after=After(
                on=K("trigger", 2, ("execute", "effect")),
                relation="did",
                waits_on="mandatory",
                what=("land",),
                supply=("measured",),
            ),
        ),
        {
            K("trigger", 2, ("execute", "effect")): Payment(
                what="land",
                when="resolution",
                supply="measured",
                count=1,
                surface="mandatory",
                leaf="Sacrifice",
                pool="lands",
            )
        },
    ),
    (
        "Back for More",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            after=After(
                on=K("ability", 0, ("effect",)),
                relation="when_did",
                waits_on="mandatory",
                what=(),
                supply=(),
            ),
        ),
        {},
    ),
    (
        "Rhystic Study",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="another",
                    how="unless",
                    arm="declined",
                    carried=False,
                    written="unless_trigger",
                ),
                Decider(
                    who="you",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                ),
            ),
        ),
        {},
    ),
    (
        "Smothering Tithe",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did_not",
                waits_on="free_option",
                what=(),
                supply=(),
                decider="another",
            ),
            outcome=(
                Outcome(
                    group=K("trigger", 0, ("execute", "sub_ability")),
                    kind="if_not",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {},
    ),
    (
        "Argothian Wurm",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="free_option",
                what=(),
                supply=(),
                decider="any_player",
            ),
        ),
        {},
    ),
    (
        "Browbeat",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            after=After(
                on=K("ability", 0, ("effect",)),
                relation="did_not",
                waits_on="free_option",
                what=(),
                supply=(),
                decider="any_player",
            ),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("sub_ability",)),
                    kind="if_not",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {},
    ),
    (
        "Creepy Doll",
        K("trigger", 0, ("execute", "effect", "win_effect", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            outcome=(
                Outcome(
                    group=K("trigger", 0, ("execute", "effect")),
                    kind="flip",
                    arm="win_effect",
                    arms=2,
                    share=0.5,
                    times=1,
                    own=False,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="chance",
                ),
            ),
        ),
        {},
    ),
    (
        "Fiery Gambit",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            outcome=(
                Outcome(
                    group=None,
                    kind="won",
                    arm="won",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="chance",
                ),
            ),
        ),
        {},
    ),
    (
        "Journey to the Lost City",
        K(
            "trigger",
            0,
            ("execute", "sub_ability", "effect", "results", 1, "effect", "effect"),
        ),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            outcome=(
                Outcome(
                    group=K("trigger", 0, ("execute", "sub_ability", "effect")),
                    kind="die",
                    arm="1",
                    arms=3,
                    share=0.5,
                    times=1,
                    own=False,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="chance",
                ),
            ),
        ),
        {},
    ),
    (
        "Tyrant's Choice",
        K("ability", 0, ("effect", "per_choice_effect", 0, "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("effect",)),
                    kind="vote",
                    arm="0",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="each_player",
                    tie_rule="arm",
                    tie_arm="1",
                    settled_by="vote",
                ),
            ),
        ),
        {},
    ),
    (
        "Outlaws' Merriment",
        K("trigger", 0, ("execute", "mode_abilities", 2, "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            outcome=(
                Outcome(
                    group=K("trigger", 0, ("execute",)),
                    kind="random",
                    arm="2",
                    arms=3,
                    share=0.3333333333333333,
                    times=1,
                    own=False,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="chance",
                ),
            ),
        ),
        {},
    ),
    (
        "Abundance",
        K("replacement", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("replacement", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="replacement",
                ),
            ),
        ),
        {},
    ),
    (
        "Godless Shrine",
        K("replacement", 0, ("mode", "decline", "effect")),
        Terms(
            role="instruction",
            ability=K("replacement", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="declined",
                    carried=False,
                    written="replacement",
                ),
            ),
        ),
        {},
    ),
    (
        "Mystic Remora",
        K("trigger", 1, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 1, ()),
            decides=(
                Decider(
                    who="you",
                    how="unless",
                    arm="declined",
                    carried=False,
                    written="unless_instruction",
                ),
            ),
            gives_up=(
                K("trigger", 1, ("execute", "sub_ability", "unless_pay", "cost")),
            ),
            conditions=(
                Condition(
                    asks="zone_fact",
                    leaf="SourceInZone",
                    whose="game",
                    placed="intervening",
                    settled="always",
                ),
            ),
        ),
        {
            K("trigger", 1, ("execute", "sub_ability", "unless_pay", "cost")): Payment(
                what="mana",
                when="resolution",
                supply="unmeasured",
                count=None,
                surface="optional",
                leaf="PerCounter",
                pool="",
            )
        },
    ),
    (
        "Fade from History",
        K("ability", 0, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            conditions=(
                Condition(
                    asks="your_board",
                    leaf="ControlsCount",
                    whose="game",
                    placed="scope",
                    settled="open",
                ),
            ),
        ),
        {},
    ),
    (
        "Oath of Lieges",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    # "The first player may search": the player whose upkeep
                    # it is, each player in turn (reads._every_players_step)
                    who="each_player",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                    aligned=True,
                ),
            ),
            # "target player who controls more lands than they do": a target
            # only some games hold, a condition of every instruction (CR
            # 603.3d; record fixes, part three, fix 6)
            conditions=(
                Condition("target_or_event", "ControlsCount", "game", "target", "open"),
            ),
        ),
        {},
    ),
    (
        "Rakshasa Gravecaller",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="you", how="may", arm="taken", carried=False, written="keyword"
                ),
            ),
            gives_up=(K("keyword", -1, ("Exploit", "payment")),),
        ),
        {
            K("keyword", -1, ("Exploit", "payment")): Payment(
                what="plain_creature",
                when="resolution",
                supply="unread",
                count=None,
                surface="optional",
                leaf="Exploit",
                pool="",
            )
        },
    ),
    (
        "Fact or Fiction",
        K("ability", 0, ("effect", "unchosen_pile_effect", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            decides=(
                Decider(
                    who="another",
                    how="splits_pile",
                    arm="declined",
                    carried=False,
                    written="pile",
                ),
            ),
            choice=(Choice(kind="pile", chooser="you"),),
        ),
        {},
    ),
    (
        "Champions of the Perfect",
        K("card", 0, ()),
        Terms(role="card", ability=None, gives_up=(K("ability", 0, ("costs", 0, 0)),)),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="reveal_behold",
                when="cast",
                supply="unmeasured",
                count=1,
                surface="mandatory",
                leaf="Behold",
                pool="",
            )
        },
    ),
    (
        "Mana Vault",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="payment",
                what=("mana",),
                supply=("measured",),
                decider="you",
            ),
        ),
        {},
    ),
    (
        "Spirit Water Revival",
        K("ability", 0, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("sub_ability",)),
                    kind="instead",
                    arm="rest",
                    arms=2,
                    share=None,
                    times=1,
                    own=True,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {},
    ),
    (
        "Spirit Water Revival",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            gives_up=(K("ability", 0, ("costs", 0, 0)),),
            conditions=(
                Condition(
                    asks="paid_or_cast",
                    leaf="AdditionalCostPaidInstead",
                    whose="yours",
                    placed="clause",
                    settled="open",
                ),
            ),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("sub_ability",)),
                    kind="instead",
                    arm="taken",
                    arms=2,
                    share=None,
                    times=1,
                    own=True,
                    held=None,
                    voters="",
                    tie_rule="",
                    tie_arm=None,
                    settled_by="condition",
                ),
            ),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="other",
                when="cast",
                supply="unmeasured",
                count=None,
                surface="optional",
                leaf="Waterbend",
                pool="",
            )
        },
    ),
    (
        "Abrade",
        K("ability", 1, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 1, ()),
            choice=(Choice(kind="spell_mode", chooser="you"),),
        ),
        {},
    ),
    (
        "Abiding Grace",
        K("trigger", 0, ("execute", "mode_abilities", 1, "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            choice=(Choice(kind="trigger_mode", chooser="you"),),
        ),
        {},
    ),
    (
        "Accomplished Automaton",
        K("trigger", 0, ("execute", "effect", "branches", 1, "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            choice=(Choice(kind="or_branch", chooser="you"),),
        ),
        {},
    ),
    (
        "Damocles Base, Sword of Kang",
        K("trigger", 0, ("execute", "effect", "branches", 1, "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            choice=(Choice(kind="or_branch", chooser="another"),),
        ),
        {},
    ),
    (
        "Khorvath's Fury",
        K("ability", 0, ("effect", "per_choice_effect", 1, "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            outcome=(
                Outcome(
                    group=K("ability", 0, ("effect",)),
                    kind="labels",
                    arm="1",
                    arms=2,
                    share=None,
                    times=1,
                    own=False,
                    held=None,
                    voters="controller",
                    tie_rule="none",
                    tie_arm=None,
                    settled_by="decider",
                ),
            ),
        ),
        {},
    ),
    (
        "Bladeback Sliver",
        K("static", 0, ("modifications", 0, "definition", "effect")),
        Terms(
            role="instruction",
            ability=K("static", 0, ("modifications", 0, "definition")),
            gives_up=(K("static", 0, ("modifications", 0, "definition", "cost", 0)),),
            conditions=(
                Condition(
                    asks="your_resources",
                    leaf="QuantityComparison[HandSize]",
                    whose="game",
                    placed="granting",
                    settled="open",
                ),
            ),
        ),
        {
            K("static", 0, ("modifications", 0, "definition", "cost", 0)): Payment(
                what="tap_self",
                when="activation",
                supply="measured",
                count=None,
                surface="mandatory",
                leaf="Tap",
                pool="",
            )
        },
    ),
    (
        "Antagonism",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            conditions=(
                Condition(
                    asks="unread",
                    leaf="a condition",
                    whose="game",
                    placed="unread",
                    settled="open",
                ),
            ),
        ),
        {},
    ),
    (
        "Agna Qel'a",
        K("replacement", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("replacement", 0, ()),
            conditions=(
                Condition(
                    asks="your_board",
                    leaf="UnlessControlsMatching",
                    whose="game",
                    placed="replacement",
                    settled="open",
                ),
            ),
        ),
        {},
    ),
    (
        "Port Town",
        K("replacement", 0, ("execute", "effect", "on_decline", "effect")),
        Terms(
            role="instruction",
            ability=K("replacement", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="declined",
                    carried=False,
                    written="on_decline",
                ),
            ),
        ),
        {},
    ),
    (
        "Agitator Ant",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="each_player",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                    aligned=True,
                ),
            ),
        ),
        {},
    ),
    (
        "Aboroth",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="unless",
                    arm="declined",
                    carried=False,
                    written="unless_instruction",
                ),
            ),
            gives_up=(
                K("trigger", 0, ("execute", "sub_ability", "unless_pay", "cost")),
            ),
            conditions=(
                Condition(
                    asks="zone_fact",
                    leaf="SourceInZone",
                    whose="game",
                    placed="intervening",
                    settled="always",
                ),
            ),
        ),
        {
            K("trigger", 0, ("execute", "sub_ability", "unless_pay", "cost")): Payment(
                what="effect_cost",
                when="resolution",
                supply="unmeasured",
                count=None,
                surface="optional",
                leaf="PerCounter",
                pool="",
            )
        },
    ),
    (
        "Changeling Hero",
        K("trigger", 0, ("execute", "effect", "branches", 0, "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            conditions=(
                Condition(
                    asks="your_board",
                    leaf="QuantityCheck[ObjectCount]",
                    whose="game",
                    placed="first_clause",
                    settled="open",
                ),
            ),
            choice=(Choice(kind="or_branch", chooser="you"),),
            unplaced=("an arm the shared effect walk prunes (branches)",),
        ),
        {},
    ),
    (
        "Oath of Lieges",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            conditions=(
                Condition("target_or_event", "ControlsCount", "game", "target", "open"),
            ),
            unplaced=(
                "another player chooses the target (no field until a number reads it)",
            ),
        ),
        {},
    ),
    (
        "Port Town",
        K("replacement", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("replacement", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                ),
            ),
        ),
        {},
    ),
    (
        "Argothian Wurm",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="any_player",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="offered",
                ),
            ),
        ),
        {},
    ),
    # ── fix round 1: the systematic misses the independent review found ──
    # "[-5]: Create a Lord of the Pit token." (the oracle's minus sign) A minus loyalty ability gives
    # up its count (CR 606.4: "The cost to activate a loyalty ability of a
    # permanent is to put on or remove from that permanent a certain number of
    # loyalty counters").
    (
        "Thomil, the Destroyer",
        K("ability", 2, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 2, ()),
            gives_up=(K("ability", 2, ("costs", 0, 0)),),
        ),
        {
            K("ability", 2, ("costs", 0, 0)): Payment(
                what="loyalty",
                when="activation",
                supply="measured",
                count=5,
                surface="mandatory",
                leaf="Loyalty",
                pool="",
            )
        },
    ),
    # "[+2]: Create a 2/2 black Zombie creature token." A plus ability puts
    # loyalty counters on (CR 606.4): it gives up nothing.
    (
        "Thomil, the Destroyer",
        K("ability", 0, ("effect",)),
        Terms(role="instruction", ability=K("ability", 0, ())),
        {},
    ),
    # "Blazing Salvo deals 3 damage to target creature unless that creature's
    # controller has Blazing Salvo deal 5 damage to them." The 5 damage is the
    # arm the creature's controller takes (CR 118.12a: "[Do something] unless
    # [a player does something else]" means "[A player may do something
    # else]. If [that player doesn't], [do something].").
    (
        "Blazing Salvo",
        K("ability", 0, ("unless_pay", "cost", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            decides=(
                Decider(
                    who="target_controller",
                    how="unless",
                    arm="taken",
                    carried=False,
                    written="unless_instruction",
                    aligned=True,
                ),
            ),
        ),
        {},
    ),
    # "Tap three untapped Elves you control: Add {G}{G}{G}." The cost gives
    # up three tapped Elves.
    (
        "Heritage Druid",
        K("ability", 0, ("effect",)),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            gives_up=(K("ability", 0, ("costs", 0, 0)),),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="other_permanents_tapped",
                when="activation",
                supply="unmeasured",
                count=3,
                surface="mandatory",
                leaf="TapCreatures",
                pool="",
            )
        },
    ),
    # "When this creature enters, look at the top three cards of your
    # library. You may reveal an artifact card from among them and put it into
    # your hand. Put the rest on the bottom …": the "you may" is phase's
    # ``up_to`` on the dig.
    (
        "Faerie Mechanist",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="you", how="may", arm="taken", carried=False, written="up_to"
                ),
            ),
        ),
        {},
    ),
    # "At the beginning of combat on each player's turn, that player may draw
    # a card." Each player decides on their own turn, you on yours.
    (
        "Peace in Our Time",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="each_player",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="named_player",
                    aligned=True,
                ),
            ),
        ),
        {},
    ),
    # "Battalion — Whenever this creature and at least two other creatures
    # attack, exile the top card of your library." The other attackers are
    # the trigger event (CR 603.4: the intervening "if" rule "only applies to
    # an 'if' that immediately follows a trigger condition").
    (
        "Boros Strike-Captain",
        K("trigger", 0, ("execute", "effect")),
        Terms(role="instruction", ability=K("trigger", 0, ())),
        {},
    ),
    # "At the beginning of your upkeep, you may look at the top card of
    # target opponent's library. If you do, you may put that card on the
    # bottom of that player's library." (Precognition). The "may" is offered
    # to you, whose library it is notwithstanding: who decides is who the
    # option is offered to, not the player the dig names.
    (
        "Precognition",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                ),
            ),
        ),
        {},
    ),
    # "When this creature enters, you may have target opponent sacrifice a
    # creature of their choice." (Predatory Nightstalker). The option is
    # yours; the opponent only sacrifices (CR 701.21a: "To sacrifice a
    # permanent, its controller moves it …"), a target you choose (CR
    # 601.2c, 603.3d). Nothing of yours is given up.
    (
        "Predatory Nightstalker",
        K("trigger", 0, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="you",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="instruction",
                ),
            ),
        ),
        {},
    ),
    # "Chain Lightning deals 3 damage to any target. Then that player or that
    # permanent's controller may pay {R}{R}. If the player does, they may
    # copy this spell …" (Chain Lightning). The "if the player does" waits on
    # the target's controller's option, not on one of yours: the arm follows
    # the option's own decider, and nothing of yours is named given up. The
    # option is a "pay" (``waits_on`` payment: G62's slice, a player who may
    # be you gives something up, so the wait is no free option on your share).
    (
        "Chain Lightning",
        K("ability", 0, ("sub_ability", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            decides=(
                Decider(
                    who="target_controller",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="named_player",
                    aligned=True,
                ),
            ),
            after=After(
                on=K("ability", 0, ("sub_ability", "effect")),
                relation="did",
                waits_on="payment",
                what=(),
                supply=(),
                decider="target_controller",
                # not the copy's own player as the record reads the copy (its
                # "you may"), though the ruling makes the payer the copier
                # ("The player putting the copy of the spell on the stack
                # controls that copy."): the backlog's
                aligned=False,
            ),
        ),
        {},
    ),
    # "Whenever a player casts a spell, they may pay {1}. If the player does,
    # they draw a card at the beginning of the next end step." (Horn of
    # Plenty). The trigger's "may" (CR 603.5) is the casting player's, each
    # player's in turn (you when you cast), not the controller's ...
    (
        "Horn of Plenty",
        K("trigger", 0, ()),
        Terms(
            role="ability",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="each_player",
                    how="may",
                    arm="taken",
                    carried=False,
                    written="trigger",
                ),
            ),
        ),
        {},
    ),
    # ... and its "if the player does" waits on that player's option, a "pay"
    # (``waits_on`` payment, G62's slice).
    (
        "Horn of Plenty",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="payment",
                what=(),
                supply=(),
                decider="each_player",
                aligned=False,
            ),
        ),
        {},
    ),
    # An "if you do" carries the decider of the option it waits on, who may be
    # you or another player. "Whenever a player attacks enchanted player with
    # one or more creatures, that attacking player may discard a card. If the
    # player does, they draw a card." (Curse of Chaos): the attacking player's
    # option, each player's on their own attack (you when you attack). The
    # discard is the attacking player's (its target names who discards), no
    # payment of yours, as Gix, Yawgmoth Praetor's "its controller may pay 1
    # life" (costs part one, item 3: a player action's player is its
    # target, terms.PLAYER_ACTIONS); the arm names nothing of yours given up,
    # the option not being yours alone. The discard is an action that gives
    # something up (``waits_on`` action: G62's slice, no free option on your
    # share); its discard, a supply the board measures, is written as a
    # payment priced on your share (G82).
    (
        "Curse of Chaos",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="action",
                what=("discard",),
                supply=("measured",),
                decider="each_player",
                aligned=True,
            ),
        ),
        {
            K("trigger", 0, ("execute", "effect")): Payment(
                what="discard",
                when="resolution",
                supply="measured",
                count=1,
                surface="optional",
                leaf="Discard",
                pool="discard",
            )
        },
    ),
    # "Whenever a creature deals combat damage to one of your opponents, its
    # controller may pay 1 life. If they do, they draw a card." (Gix, Yawgmoth
    # Praetor): the creature's controller's option, whoever that is; a "pay"
    # (``waits_on`` payment, G62's slice) of 1 life, priced on your share (G82).
    (
        "Gix, Yawgmoth Praetor",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="payment",
                what=("life",),
                supply=("measured",),
                decider="each_player",
                aligned=True,
            ),
        ),
        {},
    ),
    # "Whenever a player casts a spell, that player may pay {2}. If the player
    # does, they draw a card." (Unifying Theory): the casting player's; a "pay"
    # (``waits_on`` payment, G62's slice).
    (
        "Unifying Theory",
        K("trigger", 0, ("execute", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="payment",
                what=(),
                supply=(),
                decider="each_player",
                aligned=True,
            ),
        ),
        {},
    ),
    # "At the beginning of combat on each player's turn, that player may draw a
    # card. If they do, they can't attack this turn and you put a peace counter
    # on this enchantment." (Peace in Our Time): each player's option on their
    # own turn, yours on yours.
    (
        "Peace in Our Time",
        K("trigger", 0, ("execute", "sub_ability", "sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 0, ()),
            after=After(
                on=K("trigger", 0, ("execute", "effect")),
                relation="did",
                waits_on="free_option",
                what=(),
                supply=(),
                decider="each_player",
                aligned=False,
            ),
        ),
        {},
    ),
    # "Station / 8+ | Flying / Whenever H.M.S. Bounty deals combat damage to a
    # player, draw a card. …" (H.M.S. Bounty, Unlikely Timeship). CR 722.2a:
    # "'{N+}[abilities]' means 'As long as this permanent has N or more charge
    # counters on it, it has [abilities].'" The tier is a static ability the
    # trigger exists under (CR 722.2), a state, not the trigger's event:
    # phase writes it on the trigger as ``EventTime(HasCounters)``, and the
    # draw is subject to it, as the condition of what grants it.
    (
        "H.M.S. Bounty, Unlikely Timeship",
        K("trigger", 1, ("execute", "effect")),
        Terms(
            role="instruction",
            ability=K("trigger", 1, ()),
            conditions=(
                Condition(
                    asks="the_card",
                    leaf="HasCounters",
                    whose="game",
                    placed="granting",
                    settled="open",
                ),
            ),
        ),
        {},
    ),
    # "At the beginning of your end step, you may sacrifice another
    # creature." The trigger's own record holds its "you may" (CR 603.5:
    # "Some triggered abilities' effects are optional (they contain 'may'
    # …)"); the sacrifice holds it once (the golden above), the "when you do"
    # waits on it.
    (
        "Ziatora, the Incinerator",
        K("trigger", 0, ()),
        Terms(
            role="ability",
            ability=K("trigger", 0, ()),
            decides=(
                Decider(
                    who="you", how="may", arm="taken", carried=False, written="trigger"
                ),
            ),
        ),
        {},
    ),
    # "Raid — If you attacked this turn, you may pay {U} rather than pay this
    # spell's mana cost. / Counter target spell." The raid clause gates its
    # own sentence, not the counter (ADR-0070's amendment "a condition is
    # read where the text puts it").
    (
        "Admiral's Order",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(role="instruction", ability=K("ability", 0, ())),
        {},
    ),
    # "Counter target instant spell if it's blue. / Draw a card at the
    # beginning of the next turn's upkeep." "If it's blue" checks the
    # countered spell only.
    (
        "Burnout",
        K("ability", 0, ("sub_ability", "effect", "effect", "effect")),
        Terms(role="instruction", ability=K("ability", 0, ())),
        {},
    ),
    # "Put a +1/+1 counter on target creature you control if it's legendary.
    # Then it fights target creature an opponent controls." The fight is
    # not under "if it's legendary".
    (
        "Ancient Animus",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(role="instruction", ability=K("ability", 0, ())),
        {},
    ),
    # "Sacrifice this enchantment, Reveal the creature type you chose: If
    # target attacking creature token is the chosen type, put three +1/+1
    # counters on it and it gains deathtouch until end of turn." One
    # sentence: the deathtouch is under the condition too (the record departs
    # from the as-written read's own-instruction exemption here: census flag
    # L47).
    (
        "A Killer Among Us",
        K("ability", 0, ("sub_ability", "effect")),
        Terms(
            role="instruction",
            ability=K("ability", 0, ()),
            gives_up=(K("ability", 0, ("costs", 0, 0)),),
            conditions=(
                Condition(
                    asks="target_or_event",
                    leaf="TargetMatchesFilter",
                    whose="game",
                    placed="carried",
                    settled="open",
                ),
            ),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="the_card",
                when="activation",
                supply="measured",
                count=1,
                surface="mandatory",
                leaf="Sacrifice",
                pool="",
            )
        },
    ),
    # "Encore {6}{W}{W}" (CR 702.141a: "'Encore [cost]' means '[Cost], Exile
    # this card from your graveyard: …'"): the keyword's record is the cost
    # leaves phase writes for it, one payment with the whitelist's standing.
    (
        "Angel of Indemnity",
        K("keyword", -1, ("Encore",)),
        Terms(
            role="keyword",
            ability=None,
            gives_up=(
                K("ability", 0, ("costs", 0, 0)),
                K("ability", 0, ("costs", 0, 1)),
            ),
        ),
        {
            K("ability", 0, ("costs", 0, 0)): Payment(
                what="mana",
                when="activation",
                supply="measured",
                count=None,
                surface="mandatory",
                leaf="Mana",
                pool="",
            ),
            K("ability", 0, ("costs", 0, 1)): Payment(
                what="the_card",
                when="activation",
                supply="measured",
                count=1,
                surface="mandatory",
                leaf="Exile",
                pool="",
            ),
        },
    ),
    # "Exploit (When this creature enters, you may sacrifice a creature.)"
    # (Silumgar Butcher; CR 702.110a: "'Exploit' means 'When this creature
    # enters, you may sacrifice a creature.'"). A creature is a supply the
    # board measures, but phase writes no cost leaf for the whitelist to read:
    # the record cannot say (unread), and the rule says what it gives up
    # (terms.UNREAD_KEYWORD_PAYMENTS).
    (
        "Silumgar Butcher",
        K("keyword", -1, ("Exploit",)),
        Terms(
            role="keyword",
            ability=None,
            decides=(
                Decider(
                    who="you", how="may", arm="taken", carried=False, written="keyword"
                ),
            ),
            gives_up=(K("keyword", -1, ("Exploit", "payment")),),
        ),
        {
            K("keyword", -1, ("Exploit", "payment")): Payment(
                what="plain_creature",
                when="resolution",
                supply="unread",
                count=None,
                surface="optional",
                leaf="Exploit",
                pool="",
            )
        },
    ),
    # "Blitz {3}{G} (If you cast this spell for its blitz cost, it gains haste
    # …)" (Caldaia Strongarm; CR 702.152a: "'You may cast this card by paying
    # [cost] rather than its mana cost'"). Mana, which the board measures,
    # with no cost leaf phase writes for it: unread.
    (
        "Caldaia Strongarm",
        K("keyword", -1, ("Blitz",)),
        Terms(
            role="keyword",
            ability=None,
            decides=(
                Decider(
                    who="you", how="may", arm="taken", carried=False, written="keyword"
                ),
            ),
            gives_up=(K("keyword", -1, ("Blitz", "payment")),),
        ),
        {
            K("keyword", -1, ("Blitz", "payment")): Payment(
                what="mana",
                when="cast",
                supply="unread",
                count=None,
                surface="alternative",
                leaf="Blitz",
                pool="",
            )
        },
    ),
]


@pytest.mark.parametrize(("name", "key", "terms", "payments"), GOLDEN)
def test_golden_record(name, key, terms, payments):
    tree = trees_for(test_card(name))[0]
    tt = tm.terms(tree)
    actual = tt[key._replace(face=tree.name)]
    assert _faceless(actual) == terms
    referred = [*actual.gives_up]
    if actual.after is not None and actual.after.on in tt.payments:
        referred.append(actual.after.on)
    assert {_faceless(k): tt.payments[k] for k in referred} == payments


def _option_whos(record: Terms) -> set[str]:
    """The players of an instruction's taken "may" (an effect's "up to"
    apart: its "if you don't" arms are the backlog's)."""
    return {
        d.who
        for d in record.decides
        if d.how == "may" and d.arm == "taken" and d.written != "up_to"
    }


def test_no_record_contradicts_its_own_option():
    """On every testkit card: an "if you do" / "if you don't" / "when you
    do" points at an instruction that has a record (or, where no clause chain
    reaches one, says so in ``unplaced``), and says whose option it waits on
    as that instruction's own deciders do (``After.decider``): yours only
    where the option is yours, the option's own player where it is not yours
    alone (naming nothing of yours given up), none for a mandatory
    instruction with no option. A trigger's own "may" is the
    same player's as the "may" its first clause writes for it."""
    wrong: list[str] = []
    afters = 0
    for tree in _snapshot_trees():
        tt = tm.terms(tree)
        for key, record in tt.items():
            if record.role == "ability" and key.origin == "trigger":
                head = tt.get(key._replace(path=("execute", "effect")))
                trigger = {d.who for d in record.decides if d.written == "trigger"}
                own = {
                    d.who
                    for d in (head.decides if head else ())
                    if d.how == "may"
                    and d.written in ("instruction", "named_player", "offered")
                }
                if trigger and own and trigger != own:
                    wrong.append(f"{tree.name}: trigger may {trigger} vs {own}")
            after = record.after
            if after is None:
                continue
            afters += 1
            if after.on is None:
                if tm.UNPLACED_AFTER not in record.unplaced:
                    wrong.append(f"{tree.name} {key.path}: points at nothing")
                continue
            if after.on not in tt:
                wrong.append(f"{tree.name} {key.path}: points at no record")
                continue
            whos = _option_whos(tt[after.on])
            if after.waits_on in ("conditional_option", "unknown"):
                continue
            if not whos:
                expected = after.decider if after.waits_on != "mandatory" else None
            elif whos == {"you"}:
                expected = "you"
            else:
                expected = next(iter(whos)) if len(whos) == 1 else "either_player"
            if after.decider != expected or (
                # a player who may be you names the discard or life it gives
                # up (G82: priced on your share); another player alone nothing
                after.decider not in (None, "you", *tm.MAY_BE_YOU)
                and (after.what or after.supply)
            ):
                wrong.append(f"{tree.name} {key.path}: {after.decider} on {whos}")
    assert afters > 500
    assert not wrong, wrong[:40]


def test_an_arm_carries_the_decider_of_its_option():
    """An "if you do" says who decides the option it waits on, not only
    yours or another's: where that player may be you or another ("that
    player", "its controller" on each player's turn), the arm carries that
    decider (each player's, you on yours) and names nothing of yours given
    up, and a reader can tell it from another player's option alone."""
    for name, waits, what in (
        # what the option gives up of that player's: a discard, a "pay", none
        # (G62's slice: a player who may be you gives something up), its
        # discard or life named (G82: priced on your share)
        ("Curse of Chaos", "action", ("discard",)),
        ("Gix, Yawgmoth Praetor", "payment", ("life",)),
        ("Unifying Theory", "payment", ()),
        ("Peace in Our Time", "free_option", ()),
    ):
        tree = trees_for(test_card(name))[0]
        afters = [r.after for r in tm.terms(tree).values() if r.after is not None]
        assert afters, name
        assert {(a.decider, a.waits_on, a.what) for a in afters} == {
            ("each_player", waits, what)
        }, name


def test_the_golden_records_cover_every_field_and_shape():
    """Between them the golden records hold every field of the record and
    every shape family of the design's §1.1 (an option, a done clause, a
    condition by placement, an exclusive outcome by kind, a free choice by
    kind, an unless, a cost by where it is written)."""
    seen: set[str] = set()
    for _name, _key, terms, payments in GOLDEN:
        for d in terms.decides:
            seen |= {
                f"who:{d.who}",
                f"how:{d.how}",
                f"arm:{d.arm}",
                f"written:{d.written}",
            }
        for c in terms.conditions:
            seen |= {f"placed:{c.placed}", f"settled:{c.settled}"}
        if terms.after is not None:
            seen |= {
                f"relation:{terms.after.relation}",
                f"waits:{terms.after.waits_on}",
                f"decider:{terms.after.decider}",
            }
        for o in terms.outcome:
            seen.add(f"outcome:{o.kind}")
        for c in terms.choice:
            seen.add(f"choice:{c.kind}")
        for p in payments.values():
            seen |= {f"when:{p.when}", f"surface:{p.surface}", f"supply:{p.supply}"}
        if terms.unplaced:
            seen.add("unplaced")
        seen.add(f"role:{terms.role}")
    wanted = {
        *(f"how:{h}" for h in ("may", "unless", "splits_pile")),
        *(f"arm:{a}" for a in ("taken", "declined")),
        *(
            f"written:{w}"
            for w in (
                "instruction",
                "trigger",
                "carried",
                "replacement",
                "offered",
                "unless_instruction",
                "unless_trigger",
                "on_decline",
                "pile",
                "keyword",
                "up_to",
            )
        ),
        *(f"who:{w}" for w in ("you", "another", "each_player", "target_controller")),
        *(
            f"placed:{p}"
            for p in (
                "clause",
                "carried",
                "first_clause",
                "intervening",
                "replacement",
                "restriction",
                "scope",
                "unread",
                "granting",
            )
        ),
        *(f"settled:{s}" for s in ("always", "open")),
        *(f"relation:{r}" for r in ("did", "did_not", "when_did", "otherwise_of")),
        *(f"waits:{w}" for w in ("free_option", "payment", "action", "mandatory")),
        *(
            f"decider:{w}"
            for w in (
                "you",
                "each_player",
                "any_player",
                "target_controller",
                None,
            )
        ),
        *(
            f"outcome:{k}"
            for k in (
                "die",
                "flip",
                "vote",
                "labels",
                "random",
                "instead",
                "otherwise",
                "if_not",
                "won",
            )
        ),
        *(
            f"choice:{c}"
            for c in (
                "spell_mode",
                "trigger_mode",
                "or_branch",
                "mode_as_entered",
                "pile",
            )
        ),
        *(f"when:{w}" for w in ("activation", "cast", "resolution")),
        *(f"surface:{s}" for s in ("mandatory", "optional")),
        *(f"supply:{s}" for s in ("measured", "unmeasured", "unread")),
        "unplaced",
        "role:card",
        "role:instruction",
    }
    assert wanted <= seen, sorted(wanted - seen)


#: The cards of the golden records: the brief's list, one for each twin of the
#: design's §2, and one for each shape family of its §1.1.
GOLDEN_CARDS = (
    "Ziatora, the Incinerator",
    "Thomil, the Destroyer",
    "Springbloom Druid",
    "Buzzard-Wasp Colony",
    "Selfcraft Mechan",
    "Magmasaur",
    "Petals of Insight",
    "Delayed Blast Fireball",
    "Plea for Power",
    "Magister of Worth",
    "Tell Me What You See",
    "Blazing Salvo",
    "Frontier Siege",
    "General Kudro of Drannith",
    "Aetherflux Conduit",
    "Conqueror's Pledge",
    "Georgiou, Terran Emperor",
    "Stillness in Motion",
    "Plan the Heist",
    "Pillar Tombs of Aku",
    "Aerie Worshippers",
    "Angelic Purge",
    "Fling",
    "Cavalier of Night",
    "Abomination of Gudul",
    "Arch of Orazca",
    "Cabal Ritual",
    "Domri Rade",
    "The First Eruption",
    "Back for More",
    "Rhystic Study",
    "Smothering Tithe",
    "Argothian Wurm",
    "Browbeat",
    "Creepy Doll",
    "Fiery Gambit",
    "Journey to the Lost City",
    "Tyrant's Choice",
    "Outlaws' Merriment",
    "Abundance",
    "Godless Shrine",
    "Mystic Remora",
    "Fade from History",
    "Oath of Lieges",
    "Rakshasa Gravecaller",
    "Fact or Fiction",
    "Champions of the Perfect",
    "Mana Vault",
    "Spirit Water Revival",
    "Heritage Druid",
    "Faerie Mechanist",
    "Peace in Our Time",
    "Boros Strike-Captain",
    "Admiral's Order",
    "Burnout",
    "Ancient Animus",
    "A Killer Among Us",
    "Angel of Indemnity",
    "Silumgar Butcher",
    "H.M.S. Bounty, Unlikely Timeship",
    "Precognition",
    "Predatory Nightstalker",
    "Chain Lightning",
    "Horn of Plenty",
    "Caldaia Strongarm",
)


def test_golden_cards_are_in_the_snapshot():
    for name in (
        "Ziatora, the Incinerator",
        "Thomil, the Destroyer",
        "Springbloom Druid",
        "Buzzard-Wasp Colony",
        "Selfcraft Mechan",
        "Magmasaur",
        "Petals of Insight",
        "Delayed Blast Fireball",
        "Plea for Power",
        "Magister of Worth",
        "Tell Me What You See",
        "Blazing Salvo",
        "Frontier Siege",
        "General Kudro of Drannith",
        "Aetherflux Conduit",
        "Conqueror's Pledge",
        "Georgiou, Terran Emperor",
        "Stillness in Motion",
        "Plan the Heist",
        "Pillar Tombs of Aku",
        "Aerie Worshippers",
        "Angelic Purge",
        "Fling",
        "Cavalier of Night",
        "Abomination of Gudul",
        "Arch of Orazca",
        "Cabal Ritual",
        "Domri Rade",
        "The First Eruption",
        "Back for More",
        "Rhystic Study",
        "Smothering Tithe",
        "Argothian Wurm",
        "Browbeat",
        "Creepy Doll",
        "Fiery Gambit",
        "Journey to the Lost City",
        "Tyrant's Choice",
        "Outlaws' Merriment",
        "Abundance",
        "Godless Shrine",
        "Mystic Remora",
        "Fade from History",
        "Oath of Lieges",
        "Rakshasa Gravecaller",
        "Fact or Fiction",
        "Champions of the Perfect",
        "Mana Vault",
        "Spirit Water Revival",
        "Heritage Druid",
        "Faerie Mechanist",
        "Peace in Our Time",
        "Boros Strike-Captain",
        "Admiral's Order",
        "Burnout",
        "Ancient Animus",
        "A Killer Among Us",
        "Angel of Indemnity",
        "Silumgar Butcher",
        "Spitting Spider",
        "Benevolent Bodyguard",
        "Ashnod's Altar",
        "Bone Splinters",
        "Bound by Moonsilver",
        "Pearl Lake Ancient",
        "Zulaport Cutthroat",
        "H.M.S. Bounty, Unlikely Timeship",
        "Precognition",
        "Predatory Nightstalker",
        "Chain Lightning",
        "Horn of Plenty",
        "Caldaia Strongarm",
    ):
        assert trees_for(test_card(name))


def _ability_site(name: str, index: int = 0) -> tm.Site:
    """The record of a card's ``index``-th unit's own node (its ability)."""
    tree = trees_for(test_card(name))[0]
    unit = tree.units[index]
    found = tm.site(tree, unit.node)
    assert found is not None
    return found


@pytest.mark.parametrize(
    ("name", "index", "paid"),
    [
        # each value written from the card's text first (``scryfall-lookup``)
        # "Sacrifice a creature: Add {C}{C}."
        ("Ashnod's Altar", 0, 1),
        # "Sacrifice a creature: Add one mana of any color."
        ("Phyrexian Altar", 0, 1),
        # "{2}{B}, Sacrifice a creature: …" and "{2}{R}, Sacrifice an
        # artifact: …": a creature, then an artifact (no creature)
        ("Shattergang Brothers", 0, 1),
        ("Shattergang Brothers", 1, 0),
        # "{1}{R}, Sacrifice a Goblin creature: …": a creature named by a type
        # is no plain creature
        ("Airdrop Condor", 0, 0),
        # "As an additional cost to cast this spell, sacrifice a creature.":
        # paid as the spell is cast, no activation
        ("Fling", 0, 0),
    ],
)
def test_creatures_paid(name, index, paid):
    """``terms.creatures_paid``: the plain creatures an activation cost gives
    up."""
    assert tm.creatures_paid(_ability_site(name, index)) == paid


@pytest.mark.parametrize(
    ("name", "spent"),
    [
        # "{R}, {T}, Exile two cards from your graveyard: …"
        ("Grim Lavamancer", (("graveyard", 2),)),
        # "{T}, Pay 7 life: Destroy target nonland permanent."
        ("Vona, Butcher of Magan", (("life", 7),)),
        # "{R}, Sacrifice a land: …"
        ("Magma Vein", (("lands", 1),)),
        # "{T}, Tap two untapped creatures you control: …"
        ("Tradewind Rider", (("tapped", 2),)),
        # "Sacrifice a creature: Add {C}{C}.": a creature is no supply here
        ("Ashnod's Altar", ()),
    ],
)
def test_supplies_spent(name, spent):
    """``terms.supplies_spent``: the measured supplies an activation cost
    spends."""
    assert tm.supplies_spent(_ability_site(name)) == spent


@pytest.mark.parametrize(
    ("name", "index", "leaves"),
    [
        # "{2}{R}, Sacrifice an artifact: …"
        ("Shattergang Brothers", 1, ("Sacrifice",)),
        # "{2}{B}, Sacrifice a creature: …": a plain creature is measured
        ("Shattergang Brothers", 0, ()),
        # "{1}{R}, Sacrifice a Goblin creature: …"
        ("Airdrop Condor", 0, ("Sacrifice",)),
        # "{1}, Return a land you control to its owner's hand: …"
        ("Meloku the Clouded Mirror", 0, ("ReturnToHand",)),
        # "{R}, {T}, Exile two cards from your graveyard: …": measured
        ("Grim Lavamancer", 0, ()),
        # "{1}{R}, Remove a +1/+1 counter or a charge counter from a permanent
        # you control: …": a cost phase could not parse, read by the shared
        # clause grammar as a typed removal's (record fixes, part six, fix 7)
        ("Ion Storm", 0, ("RemoveCounter",)),
    ],
)
def test_unmeasured_costs(name, index, leaves):
    """``terms.unmeasured_costs``: the cost leaves an activation cost gives up
    whose supply the count-once whitelist does not measure."""
    assert tm.unmeasured_costs(_ability_site(name, index)) == leaves


@pytest.mark.parametrize(
    ("name", "found"),
    [
        # "Enchantment Creature — Saga Dragon"
        ("Summon: Bahamut", True),
        # "Enchantment Creature — Saga Elemental"
        ("Summon: Shiva", True),
        # "Enchantment Creature — Saga Faerie"
        ("Summon: Magus Sisters", True),
        # "Enchantment — Saga": no creature
        ("The Eldest Reborn", False),
        # "Enchantment": no Saga
        ("Grave Pact", False),
    ],
)
def test_rule_site(name, found):
    """``terms.rule_site``: the record of a Saga creature's own sacrifice (CR
    704.5s), none for a card the rule's link is not built for."""
    tree = trees_for(test_card(name))[0]
    site = tm.rule_site(tree, "Saga")
    assert (site is not None) is found
    if site is not None:
        assert site.record.role == "keyword"
        assert not tm.conditional(site)
