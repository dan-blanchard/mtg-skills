"""The nodes our parser writes that no record of phase's shows (``oracle.shapes``)."""

import copy

import pytest
from test_our_rules_are_listed import snapshot_records

from mtg_utils._card_ir.mirror.build import our_nodes
from mtg_utils._card_ir.mirror.infer import infer_schema
from mtg_utils._card_ir.mirror.loader import fits
from mtg_utils._card_ir.mirror.schema import MirrorSchema
from mtg_utils._card_ir.oracle.shapes import SHAPES
from mtg_utils._card_ir.oracle.slots import SLOTS
from mtg_utils._card_ir.trees import _committed_schema, drifted_faces
from mtg_utils.testkit import test_phase_records

#: What our slots are called, without the type they stand in.
OUR_NAMES = {name for slot in SLOTS for name in slot.name.split("::")[1:]}


def without(ours: list[tuple[str, dict]], schema: MirrorSchema) -> MirrorSchema:
    """``schema`` as phase's records alone make it: the examples ``ours`` counted out,
    with the groups and the fields only they have. A one-key variant is not counted; it
    goes when nothing but ours stands under it."""
    out = copy.deepcopy(schema)
    taken = infer_schema([], ours=ours)
    for held, gone in ((out.tagged, taken.tagged), (out.structs, taken.structs)):
        for key, group in gone.items():
            held[key].count -= group.count
            for name, spec in group.fields.items():
                held[key].fields[name].seen -= spec.seen
                if not held[key].fields[name].seen:
                    del held[key].fields[name]
            if not held[key].count:
                del held[key]
    # one key in one key ("ActivateAsThoughUnactivated": {"tag": ...}): what stands under
    # a name of ours is ours, though phase has a field "tag" elsewhere
    named = {
        n for key, names in taken.variants.items() for n in names if n in OUR_NAMES
    }
    while gone := {
        (key, name)
        for key, names in taken.variants.items()
        for name in names & out.variants.get(key, set())
        if name in _held_under(taken) - _held_under(out) or key in named
    }:
        for key, name in gone:
            out.variants[key].discard(name)
            if not out.variants[key]:
                del out.variants[key]
    return out


def _held_under(schema: MirrorSchema) -> set[str]:
    """The fields and the variants something stands under."""
    tagged = (key for key, _tag in schema.tagged)
    return {*schema.structs, *schema.variants, *tagged}


def phase_alone(schema: MirrorSchema) -> MirrorSchema:
    """``schema`` without any node of ours."""
    return without(our_nodes(), schema)


def test_what_is_ours_is_counted_out_whole():
    """An example of ours may bring a node, a field on one of phase's, a one-key variant
    or a struct: without them the mirror is what phase's records alone make it."""
    kind = {"type": "Typed", "type_filters": ["Creature"], "properties": []}
    ours = [
        ("qty", {"type": "MadeUp", "of": {"MadeUpKind": {"type": "Typed"}}}),
        (
            "qty",
            {"type": "HandSize", "player": {"type": "Controller"}, "made_up": kind},
        ),
        ("restrictions", {"MadeUpGate": {"made_up_filter": kind}}),
        # one key in one key, the inner one a field phase has elsewhere
        ("mode", {"ActivateAsThoughUnactivated": {"tag": {"type": "Exhaust"}}}),
        ("made_up_place", {"first": 1, "second": "x"}),
    ]
    records = snapshot_records()
    phase, both = infer_schema(records), infer_schema(records, ours=ours)

    def told(schema: MirrorSchema) -> tuple:
        """What the loader asks of a mirror: groups, their fields, how often."""
        groups = {**schema.tagged, **schema.structs}
        fields = {
            k: {n: s.seen for n, s in g.fields.items()} for k, g in groups.items()
        }
        return fields, {k: g.count for k, g in groups.items()}, schema.variants

    assert told(both) != told(phase)
    assert told(without(ours, both)) == told(phase)


@pytest.fixture(scope="module")
def schema() -> MirrorSchema:
    held = _committed_schema()
    assert held is not None
    return held


# invariant: ``without`` changed for a slot; each older shape stays as it was
@pytest.mark.parametrize("shape", SHAPES, ids=lambda s: s.card)
def test_a_shape_loads_and_phase_alone_has_it_not(shape, schema):
    assert fits(shape.node, shape.at, schema)
    assert not fits(shape.node, shape.at, phase_alone(schema))


# invariant: a shape nobody uses any more goes
@pytest.mark.parametrize("shape", SHAPES, ids=lambda s: s.card)
def test_a_shape_is_what_its_card_needs(shape, schema):
    recs = test_phase_records(shape.card)
    assert drifted_faces(recs, schema) == ()
    assert drifted_faces(recs, phase_alone(schema)), "no rule writes it any more"


def test_a_shape_says_which_type_of_phases_it_is():
    assert all("::" in s.phase and ".rs" in s.phase for s in SHAPES)
