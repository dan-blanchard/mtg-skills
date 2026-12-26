"""A loss you choose is not a loss (ADR-0070's amendment of 2026-12-21, by decision 129).

The readout's removal figures on your own side (``families._leave_read``): ``"yours"``
counts the permanents a card takes of yours whatever you choose, and
``AIMED_AT_YOUR_OWN`` the ones it takes only where you aim it at your own or choose to
give them up (``labels.taken_from_you``, over ``DeathLink.avoidable``). Real cards by the
public entry (``value_readout.card_readout``).
"""

from dataclasses import replace
from types import SimpleNamespace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import labels as lb
from mtg_utils._analysis.links import paid as pa
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._card_ir.crosswalk.reads import GIVER_EACH

AIMED = fm.AIMED_AT_YOUR_OWN
#: A loss that is an ability's price stands apart (``links/paid.py``).
PAID = fm.pa.PAID


def _own(figures) -> dict[str, float]:
    """The parts of your own side among a removal family's figures, the blinks' and the
    alternatives' left out."""
    return {
        f.part: f.value
        for f in figures
        if f.part.startswith("yours")
        and not f.part.endswith((fm.REENTERED, fm.REUSED, fm.ALTERNATIVE))
    }


def _removal(name: str, board=LIMITED) -> tuple:
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    return next(f.figures for f in read.families if f.family == "removal")


#: The share of its turns a creature of yours is gone, for one that comes back, by hand
#: from the counted curves; 1 for one dead or given up as a price.
AWAY = {
    # returned to hand: still there on .80, .46, .31, .23 ... of the rounds after, over the
    # 1, .74, .60, .50 ... it would have stayed: .41 on own turn 2, .51 on 5, .55 on 8
    "Aviary Mechanic": 0.475,
    "Kor Skyfisher": 0.475,
    # exiled until the five-mana creature leaves, 1, .74, .60 ... of the same rounds: .71
    # on own turn 5, .78 on 8
    "Abdel Adrian, Gorion's Ward": 0.75,
}


def _lost(name: str, whole: float) -> object:
    """``whole`` for the turns the creature is gone, within a twentieth."""
    return pytest.approx(
        whole * AWAY.get(name, 1.0), rel=0.05 if name in AWAY else None
    )


# invariant: the price's own count of creatures was read before this slice
@pytest.mark.parametrize(
    "name",
    [
        # the object its own Aura spell targeted (CR 115.1b, 303.4a)
        "Dead Weight",
        # the same, by a cost the Aura hands the enchanted permanent
        "Minimus Containment",
        # "it deals 5 damage to it instead": the target it already has
        "Bring Low",
        # "and all other creatures with the same name as that creature"
        "Sever the Bloodline",
        # a player you pick
        "Diabolic Edict",
        "Settle the Wreckage",
        # bargain (CR 702.166a): "you may sacrifice"
        "Torch the Tower",
        # "forage or pay {B}": another way to pay
        "Feed the Cycle",
        # "you may return another permanent you control to its owner's hand"
        "Aviary Mechanic",
        # evoke (CR 702.74a), blitz (CR 702.152a)
        "Fury",
        "Caldaia Strongarm",
        # "you may ... rather than pay this spell's mana cost" (CR 118.9)
        "Delraich",
        # "sacrifice any number of other permanents"
        "God-Eternal Bontu",
        # "exile any number of other nonland permanents you control"
        "Abdel Adrian, Gorion's Ward",
        # "sacrifice this creature unless you discard a card" (CR 118.12a)
        "Argentum Masticore",
        # "you may discard a card. If you don't, sacrifice this creature"
        "Lim-Dûl's Paladin",
        # a copy of a legendary creature you chose to copy (CR 704.5j)
        "The Fire Crystal",
    ],
)
def test_what_you_choose_is_no_loss(name):
    own = _own(_removal(name))
    # a price given up (Torch the Tower's bargain, ``yours: paid``) is its own part
    assert set(own) == ({AIMED, pa.PAID} if name == "Torch the Tower" else {AIMED})
    # findable still, at the removal number's own reading of your side
    card = testkit.test_card(name)
    # Torch the Tower's sacrifice is its price, ``yours: paid`` alone
    aimed = (lambda lk: lk.route != "sacrifice") if pa.PAID in own else None
    whole = im.impact(card, LIMITED, "yours", accepts=aimed)[0]
    # a price of three creatures (Delraich) is three (``paid.price``)
    several = max(map(pa.price, im.counted_links(card, share=im.side_share("yours"))))
    assert own[AIMED] == _lost(name, whole * several)
    assert whole > 0


# invariant: each was a loss before the rule and is one after it
@pytest.mark.parametrize(
    "name",
    [
        # "As an additional cost to cast this spell, sacrifice an artifact or creature"
        "Deadly Dispute",
        # "return a permanent you control to its owner's hand"
        "Kor Skyfisher",
        # "if you cast it, destroy that creature": no way of yours to cast it
        "The Sibsig Ceremony",
        # "sacrifice it unless you exile another creature you control" (CR 702.72a)
        "Changeling Hero",
        # an opponent activates it: no pump of yours
        "Oft-Nabbed Goat",
        # exploit (CR 702.110a, 702.110b): a sacrifice the payoff waits on
        "Sidisi, Undead Vizier",
        "Rot-Tide Gargantua",
        # symmetric: a sweep, an edict on each player, a sweep you may cause
        "Damnation",
        "Fleshbag Marauder",
        "Ill-Timed Explosion",
    ],
)
def test_what_is_taken_whatever_you_choose_stays_a_loss(name):
    own = _own(_removal(name))
    assert set(own) <= {"yours", PAID, f"{PAID} artifact"}
    card = testkit.test_card(name)
    whole = im.impact(card, LIMITED, "yours")[0]
    assert sum(own.values()) == _lost(name, whole)
    assert whole > 0


@pytest.mark.parametrize(
    ("name", "board", "loss", "aimed"),
    [
        # "sacrifice a creature. Destroy target creature.": the creature paid on every
        # cast, a 1-mana spell's casts a seen copy (0.7808 / 0.6484) x 1; its kill aimed
        # at your own, a 1-mana removal spell's casts (0.7905 / 0.6327) x 1; cast only
        # where a creature is there to give up (row ``ways.must_pay``)
        ("Bone Splinters", LIMITED, 0.7209, 0.7448),
        ("Bone Splinters", BRAWL, 0.5725, 0.5763),
        # "you may sacrifice another creature. When you do, ...": the reflexive
        # trigger fires only for that sacrifice (CR 603.12), so it is charged on a
        # 4-mana creature's casts (0.7885 / 0.5785) x 1 where another creature is there
        # (0.7754 / 0.6305 of those turns); the damage "to any target" aimed at your own
        # is apart
        ("Heart-Piercer Manticore", LIMITED, 0.6161, 0.6473 * 0.7754),  # from the code
        ("Heart-Piercer Manticore", BRAWL, 0.3647, 0.4838 * 0.6305),
        # both ways to pay give up a creature: "sacrifice a creature or sacrifice a
        # modified creature"
        # (a named price as often as its kill: mends-a)
        ("Lethal Throwdown", LIMITED, 0.7905, 0.7905),
        # "sacrifice it unless it escaped": the card, on a 3-mana creature's casts
        # (0.8372 / 0.6539) x 1; its 3 damage aimed at your own is the rest of what
        # was charged before (1.6120 / 1.2420)
        # exploit's creature is charged; "destroy target non-Demon creature" aimed at
        # your own is apart
        ("Silumgar Butcher", LIMITED, 0.7441, 0.6885),  # from the code
    ],
)
def test_a_forced_cost_is_charged_alone(name, board, loss, aimed):
    own = _own(_removal(name, board))
    (price,) = set(own) - {AIMED}  # a price's own part, or another loss
    assert price in ("yours", PAID)
    assert loss * 0.995 < own[price] < loss * 1.005
    assert aimed * 0.995 < own[AIMED] < aimed * 1.005


@pytest.mark.parametrize(
    ("name", "board", "loss"),
    [
        # a 4-mana sweep's casts a seen copy (0.6721 / 0.4278) x your creatures there
        # (2.10 / 1.92)
        ("Damnation", LIMITED, 1.4113),
        ("Damnation", BRAWL, 0.8214),
    ],
)
# invariant: a symmetric effect keeps its parts and their figures
def test_a_sweep_does_not_move(name, board, loss):
    figures = {f.part: f.value for f in _removal(name, board)}
    assert set(figures) == {"theirs", "yours"}
    assert loss * 0.995 < figures["yours"] < loss * 1.005


def test_the_noncreature_permanents_read_the_same_rule():
    """Epicenter: "Target player sacrifices a land" is aimed; its threshold, "each
    player sacrifices all lands they control instead", takes yours."""
    parts = {f.part: f.value for f in _removal("Epicenter")}
    assert set(parts) == {"theirs: land", "yours: land", f"{AIMED}: land"}
    assert parts["yours: land"] > parts[f"{AIMED}: land"] > 0


def test_an_alternative_reads_the_same_rule():
    """Angelic Purge, "sacrifice a permanent. Exile target artifact, creature, or
    enchantment": what the exile could take instead of a creature is aimed, never the
    cost's."""
    parts = {f.part for f in _removal("Angelic Purge")}
    alternatives = {p for p in parts if p.endswith(fm.ALTERNATIVE)}
    assert {f"{PAID} land", AIMED} <= parts
    assert f"{AIMED}: artifact, {fm.ALTERNATIVE}" in alternatives
    assert not {p for p in alternatives if p.startswith("yours: ")}


def test_the_alternatives_of_both_parts_are_counted_apart():
    """Curse of the Cabal: "Target player sacrifices half the permanents they control"
    is aimed; suspended, each player on their upkeep may sacrifice one, and yours is
    fewer than half."""
    parts = {f.part: f.value for f in _removal("Curse of the Cabal")}
    ours, aimed = (parts[f"{p}: artifact, {fm.ALTERNATIVE}"] for p in ("yours", AIMED))
    assert 0 < ours < aimed


def test_an_option_of_a_choice_reads_the_same_rule():
    """Dromoka's Command, "Target player sacrifices an enchantment", read alone. Its fight
    mode's own loss, your creature in the fight, has a figure since G751: no aimed part."""
    card = testkit.test_card("Dromoka's Command")
    parts = {
        f.part
        for option in vr.option_readouts(card, LIMITED)
        for fam in option.families
        if fam.family == "removal"
        for f in fam.figures
    }
    assert f"{AIMED}: enchantment" in parts
    yours = {p for p in parts if p == "yours" or p.startswith("yours: ")}
    assert yours == {fm.YOUR_FIGHTER}


def test_a_second_cast_reads_the_same_rule():
    """Phlage cast again by its escape: its own end is its body's to say (mends-a), its
    damage yours only if aimed at your own."""
    card = testkit.test_card("Phlage, Titan of Fire's Fury")
    read = vr.card_readout(card, LIMITED)
    again = next(f.figures for f in read.families if f.family == "second cast")
    head = "second cast (escape): removal: "
    own = {f.part.removeprefix(head) for f in again if f.part.startswith(head)}
    assert AIMED in own
    assert "yours" not in own


def test_a_plan_part_names_your_side_by_the_same_rule():
    """Goblin Bombardment's links as plan value reads them (``Family.parts``): the
    creature its cost sacrifices is yours, its damage yours only if aimed at your own."""
    leave = next(f for f in fm.FAMILIES if f.name == "leave")
    rows = fm.link_rows(
        leave, testkit.test_card("Goblin Bombardment"), LIMITED, parts=True
    )
    named = {
        (link.role, part)
        for link, row in rows
        if row["state"] == "sized"
        for part, _unit, _value in row["parts"]
    }
    assert named == {("cost", "yours"), ("effect", AIMED), ("effect", "theirs")}


def test_the_links_stay_what_they_are():
    """Every link is counted still (a card aimable at your own permanents stays
    findable), each on one side of the rule."""
    card = testkit.test_card("Bone Splinters")
    taken = lb.taken_from_you(card)
    links = im.counted_links(card, share=im.side_share("yours"))
    assert {(link.role, link.avoidable, taken(link)) for link in links} == {
        ("cost", False, True),
        ("effect", False, False),
    }


def test_the_opponents_permanents_are_no_loss_of_yours():
    """Massacre Wurm: "creatures your opponents control get -2/-2"."""
    card = testkit.test_card("Massacre Wurm")
    links = im.counted_links(card, share=im.side_share("yours"))
    assert links
    assert not any(map(lb.taken_from_you(card), links))


def test_an_edict_beside_a_target_is_no_part_of_the_shot():
    """Bring Low's "it deals 5 damage to it instead" is its target's; the same link
    aimed at nothing (mechanics alone) is no loss, and with a player who gives the permanent up (``giver`` each: mechanics alone, no
    printed card has one beside a target) would be a loss."""
    card = testkit.test_card("Bring Low")
    taken = lb.taken_from_you(card)
    links = im.counted_links(card, share=im.side_share("yours"))
    assert [link.amount for link in links] == [3, 5]
    second = replace(links[1], targeted=False)
    assert not taken(second)
    assert taken(replace(second, giver=GIVER_EACH))


# invariant: the removal number told the shares' links apart by other facts alone
@pytest.mark.parametrize("name", ["Blazing Salvo", "Goblin Barrage"])
def test_the_new_fact_tells_no_two_links_apart(name):
    """Whose option it is can differ by share (``avoidable``), and so can no number:
    each share builds the same links ("unless that creature's controller has Blazing
    Salvo deal 5 damage to them"), and a need page's ``"any"`` side pairs them."""
    card = testkit.test_card(name)
    assert card_leave_links(card, "you") == card_leave_links(card, "another")
    assert im.impact(card, LIMITED, "any")[0] > 0


# invariant: each was a loss before the rule and is one after it
@pytest.mark.parametrize(
    "name",
    [
        # "you may sacrifice another creature. If you do, you gain X life and draw X
        # cards": the action is a cost, paid as it resolves (CR 118.12), and the draw
        # it buys is counted
        "Disciple of Freyalise",
        # "you may pay {3} and sacrifice it. If you do": the sacrifice the "you may"
        # is carried to before the wait
        "Canoptek Wraith",
    ],
)
def test_a_cost_an_if_you_do_waits_on_is_a_loss(name):
    own = _own(_removal(name))
    assert set(own) <= {"yours", PAID}
    card = testkit.test_card(name)
    whole = im.impact(card, LIMITED, "yours")[0]
    # an "if you do" that waits on it and nothing else: at the condition value too
    often = LIMITED.conditional if name == "Canoptek Wraith" else 1
    assert sum(own.values()) == pytest.approx(whole * often)
    assert whole > 0


@pytest.mark.parametrize(
    "name",
    [
        # "if you do, that player discards ...": phase left the discard unread, so
        # nothing typed waits on the sacrifice
        "Whispering Specter",
    ],
)
def test_an_option_nothing_typed_waits_on_is_no_loss(name):
    assert set(_own(_removal(name))) == {AIMED}


@pytest.mark.parametrize(("decider", "price"), [("you", True), ("another", False)])
def test_an_option_of_anothers_is_no_price(decider, price):
    """The machinery alone, on a stand-in record: an "if you do" that waits on a
    payment another player chooses is no price of yours. No legal card's leave link
    meets such a wait, so no real card can show it."""
    wait = tm.After("on", "did", "payment", (), (), decider)
    terms = SimpleNamespace(
        asked_by={"on": [wait]},
        typed_wait=lambda _on, _w: True,
        carried_before_wait=lambda _on: (),
    )
    site = SimpleNamespace(record=None, terms=terms, key="on")
    assert tm.paid_on_resolution(site) is price
