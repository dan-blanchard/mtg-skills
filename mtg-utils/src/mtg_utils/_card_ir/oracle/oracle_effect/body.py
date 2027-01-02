"""What an instruction gives: the whole body, not its effect alone (phase:
``ParsedEffectClause`` in ``parser/oracle_ir/ast.rs``, lowered to an
``AbilityDefinition``). "Until end of turn", "you may", "up to two" and "each opponent"
stand on the body, beside the effect."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_target import Thing

CONTROLLER = {"type": "Controller"}
#: Phase's word for a counter "of that kind", behind "for each kind of counter".
_THAT_KIND = {"type": "RebindToIteratedKind"}
#: A body with every field at rest, as phase writes one.
AT_REST = {
    "kind": "Spell",
    "cost": None,
    "duration": None,
    "description": None,
    "target_prompt": None,
    "condition": None,
    "optional_targeting": False,
    "optional": False,
    "forward_result": False,
}


@dataclass(frozen=True)
class Body:
    """One instruction, in phase's own fields. ``acted_on``: the object the next one
    may call "it". ``actor``: the third person who did it, if one did; ``declares``:
    phase's number for a player the instruction chose ("target player"), or for the
    object of a bare "choose target ...". ``also``: the
    same verb on a second object, a body of its own at phase ("target creature and each
    other creature that shares a color with it"). ``repeat_for``: it is done once for
    each of so many. ``resolves``: what it acts on is no target, and is picked as the
    instruction is followed. ``onset``: phase's word for a base size that is there from
    the moment the object is. ``listed``: it is one more of the targets a sentence
    lists, with one verb or for each color, which are all chosen together (CR 601.2c:
    "untap target creature and target land"). ``unless_pay``: it is not done where a
    player does what is said behind its "unless" (CR 118.12a): who, and what.
    ``of_that_kind``: the counter it puts is of the kind its repeat is at, and not of
    the one that stands in its effect. ``offered_to``: the player who may do it, where
    that is not you ("target opponent may ..."). ``left``: of one that is ``also`` done,
    how much of the words is left where its own object begins."""

    effect: dict
    duration: str | None = None
    optional: bool = False
    multi_target: dict | None = None
    player_scope: dict | None = None
    condition: dict | None = None
    acted_on: Named | None = None
    actor: object = None
    declares: int | None = None
    also: Body | None = None
    repeat_for: dict | None = None
    onset: str | None = None
    resolves: bool = False
    listed: bool = False
    unless_pay: dict | None = None
    of_that_kind: bool = False
    offered_to: dict | None = None
    left: int | None = None

    def fields(self) -> dict:
        """The fields it writes on phase's body, those at rest left out."""
        said = {
            "duration": self.duration,
            "optional": self.optional or None,
            "optional_player": self.offered_to,
            "multi_target": self.multi_target,
            "player_scope": self.player_scope,
            "condition": self.condition,
            "declares_chosen_group": self.declares,
            "repeat_for": self.repeat_for,
            "repeat_timing": "SimultaneousInstances" if self.repeat_for else None,
            "entry_onset": self.onset,
            "target_choice_timing": "Resolution" if self.resolves else None,
            "instruction_join": "ListSlot" if self.listed else None,
            "unless_pay": self.unless_pay,
            "iteration_kind_binding": _THAT_KIND if self.of_that_kind else None,
        }
        return {name: value for name, value in said.items() if value is not None}


def on(thing: Thing, effect: dict, *, duration: str | None = None) -> Body:
    """An instruction on ``thing``: its number of targets goes to the body."""
    return Body(
        effect,
        duration=duration,
        multi_target=thing.multi,
        acted_on=thing.named(),
    )


#: An arm of the instruction grammar: what is read depends on what was named before.
Arm = Callable[[ParseContext], comb.Parser[Body]]
