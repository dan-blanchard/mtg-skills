"""Either/or outcomes S8: the removal and mana numbers weigh an "instead" and an
"if you don't" (ADR-0070's amendment "either/or outcomes: "instead" and "if you
don't", weighed").

Machinery tests on fictional links, each failing when its kind's read is
disabled (taken out of ``impact.WEIGHED`` / ``mana_impact.WEIGHED``) or its hold
removed (``impact.unread_arms``), and real cards (ADR-0056) through the public
entries on the real boards. Each real card's expected value is worked from its
text: its links' readings before the weighing (each arm's own worth, the arm its
condition gives already at the one condition value, 0.70), the other arm at the
rest of it (0.30), added; the range around it is narrower than its move."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from mtg_utils._analysis.links import impact as removal
from mtg_utils._analysis.links import labels
from mtg_utils._analysis.links import mana_impact as mana
from mtg_utils._analysis.links.deaths import DeathLink
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils.testkit import test_card

_BOARDS = (LIMITED, BRAWL, COMMANDER)
_CARD = {"name": "Imaginary Replacer", "type_line": "Instant", "cmc": 2}
_GROUP = (_CARD["name"], "ability", 0, ("sub_ability",))


def _arm(arm: str, kind: str = "instead", *, held: bool | None = None) -> Branch:
    """The fictional ability's "[rest]. If [condition], [taken] instead."
    (CR 614.1a: "Effects that use the word "instead" are replacement
    effects"), one arm of it."""
    return Branch(_GROUP, kind, arm, 2, None, own=True, held=held)


def _death(*branch: Branch, verb: str, **facts: object) -> DeathLink:
    """A fictional destroy of an opponent's creature by the fictional spell, in
    the outcomes ``branch``; ``verb`` names it."""
    link = DeathLink(
        card=_CARD["name"],
        route="destroy",
        rule="",
        certain=True,
        whose="theirs",
        reach="one",
        role="effect",
        delivery="spell",
        repeatable=False,
        verb=verb,
        ability=f"{_CARD['name']}|spell",
        branch=branch,
    )
    return replace(link, **facts) if facts else link


def _removal(monkeypatch, worths: dict[DeathLink, float], arms=None) -> float:
    """``impact.impact`` of the fictional card on the opponents' side on
    Commander, its counted links ``worths``' keys (held as ``counted_links``
    holds them, by ``arms``: the record's arms and whether each holds an
    instruction the family reads), each read at its literal worth times the
    number's own chance of a use (``impact._chance``)."""
    by_verb = {link.verb: worth for link, worth in worths.items()}

    def links(_card, **_kwargs):
        return removal.arms_held(list(worths), arms or {})

    def worth(_card, link, board, _side, **_kwargs):
        return by_verb[link.verb] * removal._chance(link, board)

    monkeypatch.setattr(removal, "counted_links", links)
    monkeypatch.setattr(removal, "card_link_impact", worth)
    assert removal._ever(_CARD, COMMANDER, "theirs") > 3.0
    return removal.impact(_CARD, COMMANDER, "theirs")[0]


def _within(got: float, want: float, tol: float) -> None:
    assert want - tol <= got <= want + tol, (got, want)


# ── S8a: an "instead" on a one-shot ────────────────────────────────────────────


def test_an_instead_weighs_its_arms_at_the_condition_value(monkeypatch):
    """ "Destroy target creature an opponent controls" read 0.5 a use, and "If
    [a condition], [a better destroy] instead" read 1.0 a use, the latter under
    its condition (its link's own, the one value 0.70): R13, the arm its
    condition gives at the value, the other at the rest, added: 0.70 x 1.0 +
    0.30 x 0.5 = 0.85; never the better arm alone (0.70), as before S8."""
    worths = {
        replace(_death(_arm("taken"), verb="taken"), conditional=True): 1.0,
        _death(_arm("rest"), verb="rest"): 0.5,
    }
    assert _removal(monkeypatch, worths) == pytest.approx(0.85)
    monkeypatch.setattr(removal, "WEIGHED", removal.WEIGHED - {"instead"})
    assert _removal(monkeypatch, worths) == pytest.approx(0.70)


def test_an_instead_with_an_arm_unlinked_is_held(monkeypatch):
    """The arm the condition gives holds an instruction the leave family reads
    but no counted link (Arrow Storm's 5 damage, typed under a
    ``ChooseOneOf``): held, the ability's best link taken as before S8, 0.5,
    not the other arm alone at the rest, 0.15. An arm that holds only verbs
    the family never reads (Divine Smite's "phases out") is weighed: the arm
    with its link at the value, 0.70 x 1.0, and nothing beside it."""
    rest = _death(_arm("rest"), verb="rest")
    reads = {_GROUP: {"taken": True, "rest": True}}
    assert removal.unread_arms([rest], reads) == {_GROUP}
    assert _removal(monkeypatch, {rest: 0.5}, reads) == pytest.approx(0.5)
    taken = replace(_death(_arm("taken"), verb="taken"), conditional=True)
    phased = {_GROUP: {"taken": True, "rest": False}}
    assert removal.unread_arms([taken], phased) == frozenset()
    assert _removal(monkeypatch, {taken: 1.0}, phased) == pytest.approx(0.70)
    # with the hold taken out, the lone rest arm reads at the rest: 0.15
    monkeypatch.setattr(removal, "unread_arms", lambda *_a: frozenset())
    assert _removal(monkeypatch, {rest: 0.5}, reads) == pytest.approx(0.15)


def test_an_instead_on_fewer_objects_is_held(monkeypatch):
    """The arm the condition gives takes one creature where the arm it
    replaces is a sweep (Marsh Casualties' "those creatures get -2/-2
    instead", typed on one target): held, the better arm read alone, 1.0,
    never 0.70 x 0.4 + 0.30 x 1.0 = 0.58 from a replacement the record did not
    carry to the replaced instruction's creatures. Fewer targets likewise."""
    sweep = _death(_arm("rest"), verb="sweep", reach="all")
    one = replace(_death(_arm("taken"), verb="one"), conditional=True)
    reads = {_GROUP: {"taken": True, "rest": True}}
    assert removal.unread_arms([sweep, one], reads) == {_GROUP}
    assert _removal(monkeypatch, {sweep: 1.0, one: 0.4}, reads) == pytest.approx(1.0)
    two = _death(_arm("rest"), verb="two", targets=2)
    assert removal.unread_arms([two, one], reads) == {_GROUP}


def test_a_repeating_upgrade_of_more_than_one_link_is_held(monkeypatch):
    """A repeating ability's "instead" whose upgrade arm holds two links the
    conservative rule holds back (repeating, with a count-once word): the
    owner's ruling G57 reads one upgrade over one plain version
    (``impact.upgrade_worths``), which this shape is not, and R13's weighing
    is the rule G57 replaced for a repeating ability. So the group is held,
    though every arm has its link and neither takes fewer objects: the
    ability's best link taken as before S8, the upgrade at its condition,
    0.70 x 1.0 = 0.70."""
    word = ("a condition",)
    taken = [
        replace(
            _death(_arm("taken"), verb=verb),
            conditional=True,
            repeatable=True,
            unpriced=word,
        )
        for verb in ("up", "also")
    ]
    rest = _death(_arm("rest"), verb="rest", repeatable=True, unpriced=word)
    reads = {_GROUP: {"taken": True, "rest": True}}
    assert removal.unread_arms([*taken, rest], reads) == {_GROUP}
    worths = {taken[0]: 1.0, taken[1]: 0.8, rest: 0.5}
    assert _removal(monkeypatch, worths, reads) == pytest.approx(0.70)


def test_a_mana_instead_weighs_its_arms(monkeypatch):
    """ "Add {B}{B}{B}. Threshold — Add {B}{B}{B}{B}{B} instead": a taken arm
    read 2.1 at its condition (0.70 x 3) beside the rest's 1.0: 2.1 + 0.30 x
    1.0 = 2.4, the owner's own example (ONE-VALUE: "weighing would give 2.4
    (0.70 x 3 + 0.30 x 1)")."""
    taken = replace(_death(_arm("taken"), verb="taken"), conditional=True)
    rest = _death(_arm("rest"), verb="rest")

    def links(_card, **_kwargs):
        return [taken, rest]

    def worth(link, _card, board, **_kwargs):
        chance = board.conditional if link.conditional else 1.0
        chance *= removal.outcomes_chance(link, board, mana.WEIGHED)
        return {"taken": 3.0, "rest": 1.0}[link.verb] * chance

    monkeypatch.setattr(mana, "counted_links", links)
    monkeypatch.setattr(mana, "link_mana", worth)
    monkeypatch.setattr(mana, "land_losses", lambda *_a, **_k: 0.0)
    assert mana.mana_impact(_CARD, COMMANDER)[0] == pytest.approx(2.4)


@pytest.mark.parametrize(
    ("name", "side", "want", "tol"),
    [
        # "Dark Temper deals 2 damage to target creature. If you control a black
        # permanent, destroy the creature instead." The destroy, 0.790 a game
        # read whole before (row DEATH L8e read it with no condition), at the
        # value, 0.553, and the 2 damage, 0.639, at the rest, 0.192: 0.745 (before the hold's level; repinned after slice H).
        ("Dark Temper", "theirs", 0.592, 0.01),  # repinned: hold's level (slice H)
        # "Galvanic Blast deals 2 damage to any target. Metalcraft — Galvanic
        # Blast deals 4 damage instead if you control three or more artifacts."
        # The 4 damage at its condition, 0.533, and the 2 damage, 0.642, at the
        # rest, 0.193: 0.726 (before the hold's level; repinned after slice H) (main took the 2 damage alone, 0.642).
        ("Galvanic Blast", "theirs", 0.613, 0.005),  # repinned: hold's level (slice H)
        # "All creatures get -2/-2 until end of turn. Infusion — If you gained
        # life this turn, destroy all creatures instead." The destroy, 5.817
        # read whole before (L8e), at the value, 4.072, and the -2/-2, 2.385, at
        # the rest, 0.716: 4.788 (before the hold's level; repinned after slice H).
        ("Withering Curse", "theirs", 3.808, 0.05),  # repinned: hold's level (slice H)
        # "deals 2 damage to each creature and each player. If you cast this
        # spell during your main phase, ... deals 3 damage ... instead." The 3
        # damage at its condition (the cast's moment, its caster's choice: a
        # condition), 2.686, and the 2 damage, 2.537, at the rest, 0.761: 3.447 (before the hold's level; repinned after slice H).
        ("Sulfurous Blast", "theirs", 2.520, 0.05),  # repinned: hold's level (slice H)
        # "Target creature or planeswalker an opponent controls phases out. If
        # that permanent is black, exile it instead." Phasing out is no leave
        # (the arm rightly worth nothing): the exile, 0.791 read whole before
        # (L8e), at the value: 0.554 (before the hold's level; repinned after slice H).
        # At a colour's share of the targets, not the value (wave1-mends): .437 / .7
        # x .22 = .137.
        ("Divine Smite", "theirs", 0.137, 0.01),
        # "Kicker {W}{W}. When this creature enters, destroy all other creatures
        # you control. If it was kicked, destroy all other creatures instead."
        # Your others die kicked or not, so the kicked arm never reads under the plain
        # one (``floored_upgrades``): 1.711, the plain arm whole. Before the floor, 1.509:
        # your side: every other creature at the kicker's value, 1.579, and
        # yours alone, 2.411, at the rest, 0.723: 2.303 (before the hold's level; repinned after slice H) (main 2.411).
        # the floor over its two ways (G538): the kicked sweep alone, yours with it
        ("Desolation Giant", "yours", 1.422, 0.02),
    ],
)
def test_an_instead_in_the_removal_number(name, side, want, tol):
    _within(impact(test_card(name), COMMANDER, side)[0], want, tol)


@pytest.mark.parametrize(
    ("name", "want"),
    [
        # "Arrow Storm deals 4 damage to any target. Raid — If you attacked
        # this turn, instead Arrow Storm deals 5 damage to that permanent or
        # player and the damage can't be prevented." phase types the 5 damage
        # under a ChooseOneOf; its row in misread_abilities.json types it in place of
        # the 4 (p3-boosts-1): the raid's share kills with 5, a little over main's 0.490.
        ("Arrow Storm", 0.496),
        # "Twinstrike deals 2 damage to each of two target creatures. Hellbent
        # — Destroy those creatures instead if you have no cards in hand." The
        # destroy's link names no creature: held, 1.007 (before the hold's level; repinned after slice H) (weighed 0.302).
        ("Twinstrike", 0.682),  # repinned: hold's level (slice H)
        # "deals X damage divided as you choose among up to two target
        # creatures and/or planeswalkers. If X is 6 or more, ... deals twice X
        # damage divided as you choose among them instead." The twice X read on
        # one target: held, 1.483 (before the hold's level; repinned after slice H) (weighed 0.999).
        ("Shatterskull Smashing", 1.170),  # repinned: hold's level (slice H)
    ],
)
def test_an_instead_held_keeps_mains_reading(name, want):
    _within(impact(test_card(name), COMMANDER, "theirs")[0], want, 0.005)


def test_an_instead_in_the_mana_number():
    """Cabal Ritual ("Add {B}{B}{B}. Threshold — Add {B}{B}{B}{B}{B} instead if
    there are seven or more cards in your graveyard", cost {1}{B}): net 3 at
    the value, 1.821, and net 1 at the rest, 1.821 / 2.1 x 0.30 = 0.260: 2.081 (before the hold's level; repinned after slice H)
    on Commander. Composer of Spring ("instead you may put a creature or land
    card from your hand onto the battlefield tapped": no mana link for it),
    held: 0.924 (before the hold's level; repinned after slice H) (weighed, 0.277)."""
    _within(
        mana_made(test_card("Cabal Ritual"), COMMANDER), 1.642, 0.01
    )  # repinned: hold's level (slice H)
    _within(
        mana_made(test_card("Composer of Spring"), COMMANDER), 0.777, 0.005
    )  # repinned: hold's level (slice H)


def test_an_instead_crosses_the_rows():
    """Gangrenous Zombies ("{T}, Sacrifice this creature: ... deals 1 damage to
    each creature and each player. If you control a snow Swamp, ... deals 2
    damage ... instead") enters Brawl's wipe row: one use, the 2 damage at its
    value and the 1 damage at the rest, reaches the line of 0.75 that the 2
    damage alone did not. The held cards keep their rows: Arrow Storm and
    Twinstrike stay in Commander's removal row."""
    assert labels.sweeps_for_a_row(test_card("Gangrenous Zombies"), BRAWL)
    for name in ("Arrow Storm", "Twinstrike"):
        assert labels.removes_for_a_row(test_card(name), COMMANDER), name


# ── S8b: an "instead" on a repeating ability (the owner's ruling G57) ──────────


def test_a_repeating_upgrade_reads_the_plain_part_and_its_capped_add():
    """G57: "A repeating ability with a better version "instead": the plain
    part in full, the ceiling on what the upgrade adds." The plain link reads
    whole (1.0 repeating, its arm's chance off); the upgrade, held back by the
    conservative rule, reads counted once 0.4 and repeating 1.4 at its
    condition, the plain version under that condition 0.2 and 0.7: the add is
    the smaller of 0.4 - 0.2 and 1.4 - 0.7, 0.2, so the use reads 1.0 + 0.2.
    Taken out (R13 alone) the plain link would read at the rest of the
    value and the upgrade at its ceiling."""
    plain = _death(_arm("rest"), verb="plain", repeatable=True)
    up = replace(
        _death(_arm("taken"), verb="up", repeatable=True),
        conditional=True,
        unpriced=("a condition",),
    )
    reads = {"plain": (0.0, 0.0), "up": (0.4, 1.4)}

    def readings(link):
        if link.verb == "plain":
            assert link.conditional
            assert "a condition" in link.unpriced
            assert link.branch == ()
            return (0.2, 0.7)
        return reads[link.verb]

    out = removal.upgrade_worths([(0.3, plain), (0.4, up)], lambda _l: 1.0, readings)
    assert [got for got, _link in out] == pytest.approx([1.0, 0.2])
    # a one-shot upgrade (not held back) keeps R13's weighing
    once = replace(up, repeatable=False, unpriced=())
    assert removal.upgrade_worths(
        [(0.3, plain), (0.4, once)], lambda _l: 1.0, readings
    ) == [
        (0.3, plain),
        (0.4, once),
    ]


@pytest.mark.parametrize(
    ("name", "board", "want", "tol"),
    [
        # "At the beginning of your upkeep, this enchantment deals 2 damage to
        # any target. If you're the monarch, it deals 7 damage instead." The 2
        # damage each upkeep, 2.221 on Commander, in full; the 7 damage counted
        # once at the value 0.399 less the 2 damage the same way 0.327, against
        # repeating 1.661 less 1.555: the add the smaller, 0.072: 2.293 (before the hold's level; repinned after slice H) (main
        # 2.221; the arms weighed with no ceiling on the add, 1.065).
        ("Court of Ire", COMMANDER, 1.630, 0.01),  # repinned: hold's level (slice H)
        ("Court of Ire", LIMITED, 0.886, 0.01),
    ],
)
def test_a_repeating_instead_in_the_removal_number(name, board, want, tol):
    _within(impact(test_card(name), board, "theirs")[0], want, tol)


@pytest.mark.parametrize(
    ("name", "want"),
    [
        # "{T}: Add one mana of any color. If you control a creature with power
        # 4 or greater, add two mana of any one color instead." The one mana
        # each turn, 3.233 on Commander, in full; a mana ability is read each
        # turn with no repeating reading, so the conditional upgrade counts
        # once: 0.998 at the value, less the one mana once at the value, 0.499:
        # 3.233 + 0.499 = 3.731 (before the hold's level; repinned after slice H) (the owner's ruling names the card: "The
        # unconditional version repeats as it reads today (3.23 mana)").
        ("Ilysian Caryatid", 3.138),  # repinned: hold's level (slice H)
        # "{T}: Add one mana ... If this creature has a +1/+1 counter on it,
        # add three mana of that type instead": 3.233 + (1.497 - 0.499) = 4.230 (before the hold's level; repinned after slice H)
        ("Incubation Druid", 3.558),  # repinned: hold's level (slice H)
    ],
)
def test_a_repeating_instead_in_the_mana_number(name, want):
    _within(mana_made(test_card(name), COMMANDER), want, 0.01)


def test_a_repeating_instead_crosses_the_rows():
    """Akoum Hellkite ("Whenever a land you control enters, this creature
    deals 1 damage to any target. If that land is a Mountain, this creature
    deals 2 damage instead") enters limited's removal row: the 1 damage in
    full, 0.146, and the 2 damage's add, 0.042, 0.188 (main read the 1 damage
    alone)."""
    card = test_card("Akoum Hellkite")
    _within(impact(card, LIMITED, "theirs")[0], 0.188, 0.003)
    assert labels.removes_for_a_row(card, LIMITED)


# ── S8c: "if you don't" ────────────────────────────────────────────────────────


def test_an_if_you_dont_after_another_players_option_adds_its_arms(monkeypatch):
    """ "Target opponent may sacrifice a creature. If they don't, destroy target
    creature they control": the sacrifice, a loss another player may decline,
    reads its own value (0.70 x 0.6, the number's ``declined``) and is not
    weighed again; the destroy, at its condition (0.70 x 1.0); added, 0.42 +
    0.70 = 1.12, never the better alone (0.70), as before S8."""
    rest = _death(_arm("rest", "if_not"), verb="rest", certain=False)
    taken = replace(_death(_arm("taken", "if_not"), verb="taken"), conditional=True)
    worths = {rest: 0.6, taken: 1.0}
    assert _removal(monkeypatch, worths) == pytest.approx(0.42 + 0.70)
    monkeypatch.setattr(removal, "WEIGHED", removal.WEIGHED - {"if_not"})
    assert _removal(monkeypatch, worths) == pytest.approx(0.70)


def test_a_free_decline_reads_the_better_arm(monkeypatch):
    """ "You may sacrifice a creature. If you don't, [another outcome]" after the
    controller's own free option (FREE-DECLINE; the glossary's "Free choice":
    "The number reads the outcome that is best for the thing it counts"):
    the sacrifice 0.6 a use, the other outcome 0.4: the better, 0.6, each
    arm whole; not the two added, and not the declining arm alone (0.4, as an
    arm settled always would read without ``outcomes.free_decline``)."""
    rest = _death(_arm("rest", "if_not", held=True), verb="rest")
    taken = _death(_arm("taken", "if_not", held=True), verb="taken")
    assert _removal(monkeypatch, {rest: 0.6, taken: 0.4}) == pytest.approx(0.6)
    from mtg_utils._analysis.links import outcomes

    monkeypatch.setattr(outcomes, "free_decline", lambda _branch: False)
    assert _removal(monkeypatch, {rest: 0.6, taken: 0.4}) == pytest.approx(0.4)


def test_a_mana_if_you_dont_another_player_pays_reads_its_own_value():
    """A Treasure another player may pay to stop ("unless that player pays
    {X}": ``ManaLink.opponent_pays``) in the arm an "if you don't" does not
    give reads its own value, never weighed again by the rest of it."""
    rest = _arm("rest", "if_not")
    assert removal.outcomes_chance(
        SimpleNamespace(branch=(rest,)),
        COMMANDER,
        mana.WEIGHED,
        reads_its_own_doing=True,
    ) == pytest.approx(1.0)
    assert removal.outcomes_chance(
        SimpleNamespace(branch=(rest,)), COMMANDER, mana.WEIGHED
    ) == pytest.approx(1 - COMMANDER.conditional)


@pytest.mark.parametrize(
    ("name", "want"),
    [
        # "You may cast the exiled card without paying its mana cost if it's an
        # instant spell with mana value 2 or less. If you don't, put that card
        # into your hand." The controller's own free option: one card either
        # way, the better outcome, the card to the hand, 1.424 (before the hold's level; repinned after slice H) on Commander
        # (main added the cast's 0.814 to it: two cards from one).
        ("Discover the Impossible", 1.133),  # repinned: hold's level (slice H)
        # "You may cast it without paying its mana cost if it's a spell with
        # lesser mana value. If you don't cast it, put it into your hand": the
        # hand, 0.659 (before the hold's level; repinned after slice H) (main 1.153)
        ("Rashmi, Eternities Crafter", 0.468),  # repinned: hold's level (slice H)
        # "You may cast it without paying its mana cost if its mana value is
        # odd. If you don't cast it, draw a card": the draw, 0.619 (before the hold's level; repinned after slice H) (main 1.034)
        ("Yennett, Cryptic Sovereign", 0.419),  # repinned: hold's level (slice H)
    ],
)
def test_a_free_decline_in_the_card_draw_number(name, want):
    _within(cards_gained(test_card(name), COMMANDER), want, 0.01)


@pytest.mark.parametrize(
    ("name", "side", "want"),
    [
        # "At the beginning of each player's upkeep, that player may sacrifice a
        # creature of their choice. If that player doesn't, they lose 5 life
        # and you sacrifice this enchantment": the decision falls to each
        # turn's active player; its one arm holding a counted link, main's
        # reading is kept with no row (0.344 (before the hold's level; repinned after slice H))
        ("Pillar Tombs of Aku", "theirs", 0.266),  # repinned: hold's level (slice H)
        # "At the beginning of each player's upkeep, that player may pay 2
        # life. If they don't, they return a permanent they control to its
        # owner's hand": 0.086 (before the hold's level; repinned after slice H), as main
        # a return to hand: the share away (.51); was 0.0665
        ("Umbilicus", "theirs", 0.034),
    ],
)
def test_an_each_turns_decision_keeps_mains_reading(name, side, want):
    _within(impact(test_card(name), COMMANDER, side)[0], want, 0.003)
