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
    the moment the object is. ``slot``: it is one of the targets of a list with one
    verb ("untap target creature and target land"). ``result``: phase's number for what
    it chooses, which the next instruction acts on; ``takes``: that number, and which
    side of the choice this one acts on."""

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
    slot: bool = False
    result: int | None = None
    takes: tuple[int, str] | None = None

    def fields(self) -> dict:
        """The fields it writes on phase's body, those at rest left out."""
        said = {
            "duration": self.duration,
            "optional": self.optional or None,
            "multi_target": self.multi_target,
            "player_scope": self.player_scope,
            "condition": self.condition,
            "declares_chosen_group": self.declares,
            "repeat_for": self.repeat_for,
            "repeat_timing": "SimultaneousInstances" if self.repeat_for else None,
            "entry_onset": self.onset,
            "target_choice_timing": "Resolution" if self.resolves else None,
            "instruction_join": "ListSlot" if self.slot else None,
            "declares_return_result": self.result and {"id": self.result},
            "reads_return_result": self.takes
            and [self.takes[0], {"side": self.takes[1]}],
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
