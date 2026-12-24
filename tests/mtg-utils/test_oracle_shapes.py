"""The nodes our parser writes that no record of phase's shows (``oracle.shapes``)."""

import copy

import pytest

from mtg_utils._card_ir.mirror.infer import infer_schema
from mtg_utils._card_ir.mirror.loader import fits
from mtg_utils._card_ir.mirror.schema import MirrorSchema
from mtg_utils._card_ir.oracle.shapes import SHAPES
from mtg_utils._card_ir.trees import _committed_schema, drifted_faces
from mtg_utils.testkit import test_phase_records


def _without_ours(schema: MirrorSchema) -> MirrorSchema:
    """``schema`` as phase's records alone make it: our examples counted out."""
    out = copy.deepcopy(schema)
    ours = infer_schema([], ours=[(s.at, s.node) for s in SHAPES])
    for key, group in ours.tagged.items():
        held = out.tagged[key]
        held.count -= group.count
        for name, spec in group.fields.items():
            held.fields[name].seen -= spec.seen
            if not held.fields[name].seen:
                del held.fields[name]
        if not held.count:
            del out.tagged[key]
    return out


@pytest.fixture(scope="module")
def schema() -> MirrorSchema:
    held = _committed_schema()
    assert held is not None
    return held


@pytest.mark.parametrize("shape", SHAPES, ids=lambda s: s.card)
def test_a_shape_loads_and_phase_alone_has_it_not(shape, schema):
    assert fits(shape.node, shape.at, schema)
    assert not fits(shape.node, shape.at, _without_ours(schema))


# invariant: a shape nobody uses any more goes
@pytest.mark.parametrize("shape", SHAPES, ids=lambda s: s.card)
def test_a_shape_is_what_its_card_needs(shape, schema):
    recs = test_phase_records(shape.card)
    assert drifted_faces(recs, schema) == ()
    assert drifted_faces(recs, _without_ours(schema)), "no rule writes it any more"


def test_a_shape_says_which_type_of_phases_it_is():
    assert all(".rs" in s.phase or s.phase.startswith("NEITHER") for s in SHAPES)
