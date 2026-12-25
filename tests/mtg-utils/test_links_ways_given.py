"""A way to cast a card that is paid in no mana (ADR-0070's amendment "a card paid for by
giving something up"): the giving way on the casts that can pay it and the plain way
on the rest (digest G548, G550), and the two policies handed out."""

import hashlib
from importlib import resources

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import labels as lb
from mtg_utils._analysis.links import ways
from mtg_utils._analysis.links import ways_inputs as wi
from mtg_utils._card_ir.paid_costs import ANY_NUMBER
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

LIMITED = im.LIMITED


def _figures(name: str, family: str, board: im.Board = LIMITED) -> dict:
    fam = fm.by_name(family)
    return {
        f.part: f.value
        for f in fm.figures_of(fam, test_card(name), board, None)
        if f.value
    }


NEVER, GIVE = vr.NEVER_GIVE, vr.GIVE


def _way(name: str, way: str, board: im.Board = LIMITED) -> vr.WayReadout:
    return next(w for w in vr.way_readouts(test_card(name), board) if w.way == way)


def _part(read: vr.WayReadout, unit: str, part: str = "") -> float:
    return sum(
        f.value
        for fam in read.families
        for f in fam.figures
        if f.unit == unit and f.part.startswith(part) and "your own" not in f.part
    )


def test_the_file_is_the_counted_one() -> None:
    # invariant: the pinned digest of the counted file
    raw = resources.files("mtg_utils.data").joinpath("ways_given.json").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "c25adfe82e60a3d3b8ce72a8520b6b5e5405a07bb2beeabe28a648e02b349d6b"
    )
    for row in wi.given().values():
        by = row["by_turn"]
        assert len(by) == 12
        assert all(0 <= share <= 1 for share in by)


def test_torch_is_bargained_on_the_casts_that_can_be() -> None:
    # .530 as a Shock; 3 damage on .521 of .781 casts, a permanent each: .610
    got = _figures("Torch the Tower", "leave")
    assert 0.605 < got["theirs"] < 0.616
    assert 0.516 < got["yours: paid"] < 0.526
    assert 0.118 < _figures("Torch the Tower", "draw")["yours"] < 0.130
    brawl = _figures("Torch the Tower", "leave", im.BRAWL)
    assert 0.508 < brawl["theirs"] < 0.518
    assert 0.411 < brawl["yours: paid"] < 0.421


def test_never_giving_a_torch_is_a_shock() -> None:
    never, give = _way("Torch the Tower", NEVER), _way("Torch the Tower", GIVE)
    # but for how long a Shock is held for a small creature, counted on spells with one
    # way to cast them alone (``impact.held_for_its_size``)
    held = im._figure("waits_for_its_size", "by_route", "damage", "2", "value")
    shock = _figures("Shock", "leave")["theirs"] / held
    assert never.gives is None
    assert _part(never, "creatures removed") == pytest.approx(shock, abs=0.001)
    assert give.gives is not None
    assert give.gives.value == pytest.approx(
        _figures("Torch the Tower", "leave")["yours: paid"]
    )
    assert _part(give, "creatures removed") == pytest.approx(
        _figures("Torch the Tower", "leave")["theirs"]
    )


def test_a_fight_is_on_the_casts_that_bargain() -> None:
    # the fight on .554 of .730 casts: .481 removed, none without it
    assert (
        0.485 < _figures("Agatha's Champion", "leave")["theirs"] < 0.495
    )  # from the code
    assert not _part(_way("Agatha's Champion", NEVER), "creatures removed")


def test_casualty_has_the_spell_twice() -> None:
    # .763 casts, .649 of them with a creature to give up, .5266 of those paid:
    # .421 plain and .342 paid, which draws twice, 1.05
    assert 1.045 < _figures("Rooftop Nuisance", "draw")["yours"] < 1.055
    assert 0.337 < _figures("Rooftop Nuisance", "leave")["yours: paid"] < 0.347
    assert not _figures("Rooftop Nuisance", "effect_events")
    give = _way("Rooftop Nuisance", GIVE)
    assert 1.095 < _part(give, "opposing permanents tapped") < 1.11
    rows = fm.card_row(test_card("Rooftop Nuisance"), LIMITED)
    assert rows["extra_read"] is True


def test_casualty_is_paid_as_often_as_counted() -> None:
    # by hand, turn by turn off the arrival table: the paid way on the chance x the
    # counted share (.3204, .5122) and read twice, the plain way on the rest
    assert 0.638 < _figures("Light 'Em Up", "leave")["theirs"] < 0.648
    assert 0.775 < _figures("Grisly Sigil", "leave")["theirs"] < 0.785


def test_a_casualty_card_nobody_counted_takes_the_pooled_share() -> None:
    assert wi.casualty_taken("no-such-card", "Sacrifice:Creature:2") == 0.4774


def test_a_gift_is_promised_as_often_as_counted() -> None:
    # by hand: a Food promised on .3189 of its .763 casts; the two life (-1.449 never
    # promised) are lost on the other .6811: -.987, .243 gifts; .725 removed either way
    assert -0.99 < _figures("Nocturnal Hunger", "life")["yours"] < -0.98
    leave = _figures("Nocturnal Hunger", "leave")
    assert 0.72 < leave["theirs"] < 0.73
    assert "yours: paid" not in leave
    gift = "GiftDelivery: theirs"
    assert 0.24 < _figures("Nocturnal Hunger", "effect_events")[gift] < 0.247
    never = _way("Nocturnal Hunger", NEVER)
    assert -1.45 < _part(never, "life points") < -1.44
    # a gift never promised hands nothing over
    assert not _part(never, "events")
    read = vr.card_readout(test_card("Nocturnal Hunger"), LIMITED)
    word = "theirs: a gift (Food) on 0.319 of the casts, a learned drawback"
    assert read.gift == _way("Nocturnal Hunger", GIVE).gift == word
    assert not never.gift


def test_what_only_a_promise_buys_is_read_on_the_promised_casts() -> None:
    # a Fish on .0458 of its casts: .243 artifacts promised every time, .011
    maw = _figures("Into the Flood Maw", "leave")
    assert 0.365 < maw["theirs"] < 0.373
    assert 0.010 < maw["theirs: artifact, alternative to its creature"] < 0.0125
    # a card on .146: .569 creature spells stopped on .854, .444 of any on .146
    pull = _figures("Long River's Pull", "countering")
    assert 0.546 < pull["measured"] < 0.556
    assert 0.05 < pull["inferred"] < 0.06


def test_a_gift_nobody_counted_reads_its_kinds_pooled_share() -> None:
    # .557 cards a promise on every cast, .3787 of the casts that promise a card: .211
    assert 0.205 < _figures("Cruelclaw's Heist", "draw")["yours"] < 0.217
    assert wi.gift_promised("no-such-card", "Food") == 0.3379
    # an extra turn: no count, promised on every cast
    assert wi.gift_promised("no-such-card", "ExtraTurn") == 1


def test_a_permanents_gift_is_the_same_drawback() -> None:
    # .837 casts x .2521 and .689 x .3385: a card handed over is no family's word
    gift = "GiftDelivery: theirs"
    assert 0.206 < _figures("Scrapshooter", "effect_events")[gift] < 0.216
    assert 0.228 < _figures("Kitnap", "effect_events")[gift] < 0.238
    # a promised Treasure either: the spell sent back is read on every cast, .782
    back = _figures("Bilbo's Gambit", "effect_events")["Bounce/spell: yours"]
    assert 0.777 < back < 0.787


def test_teamwork_is_taken_when_the_power_is_there() -> None:
    # 3 life on the casts with creatures of power 2 to tap: .78 of them, in the figure
    assert 1.58 < _figures("Cruel Alliance", "life")["yours"] < 1.75
    assert vr.way_readouts(test_card("Cruel Alliance"), LIMITED) == ()


def test_that_creature_is_the_one_the_spell_aims_at() -> None:
    # 4 damage for 2 on .71 of its casts (.531 alone, .388 plain), none of yours
    got = _figures("Helicarrier Strike", "leave")
    assert 0.47 < got["theirs"] < 0.51
    assert "yours" not in got


def test_evidence_makes_the_spell_cheaper_and_never_later() -> None:
    casts = [
        sum(n for _t, n in on.arrival.turns(way["cmc"], on.reaches, "removal"))
        for way, on in ways.card_ways(test_card("Bite Down on Crime"), LIMITED)
    ]
    printed = sum(n for _t, n in LIMITED.arrival.turns(4, LIMITED.reaches, "removal"))
    assert len(casts) == 2
    assert printed < sum(casts) < printed * 1.1
    # .748 casts of a four-mana bite remove .657
    assert 0.657 < _figures("Bite Down on Crime", "leave")["theirs"] < 0.72


def test_a_cut_paid_for_is_read_and_owes_nothing() -> None:
    for name in ("Hamlet Glutton", "Bite Down on Crime"):
        row = fm.card_row(test_card(name), LIMITED)
        assert not [a.owed for a in ac.classify(row) if a.owed]


def test_a_glutton_bargained_is_one_cast_for_less() -> None:
    # a body and its 3 life once, earlier where it can bargain: 11.41 against 9.27
    body = next(f for f in fm.CARD_FAMILIES if f.name == "body")
    (got,) = [
        f.value
        for f in fm.figures_of(body, test_card("Hamlet Glutton"), LIMITED, None)
        if f.value
    ]
    assert 14.03 < got < 14.19  # from the code  ; the curve by size, 2026-12-24
    assert (
        0.586 < _figures("Hamlet Glutton", "leave")["yours: paid"] < 0.617
    )  # from the code
    never = _way("Hamlet Glutton", NEVER)
    assert (
        11.06 < _part(never, "points of win chance") < 11.17
    )  # from the code  ; the curve by size, 2026-12-24


def test_a_choice_of_costs_reads_the_arm_of_mana() -> None:
    # exile for five mana: Eviscerate's class, .746 casts x .915
    assert 0.66 < _figures("Eaten Alive", "leave")["theirs"] < 0.70
    assert "yours: paid" not in _figures("Eaten Alive", "leave")
    never, give = _way("Eaten Alive", NEVER), _way("Eaten Alive", GIVE)
    assert never.gives is None
    assert give.gives is not None
    # a creature to give up on .62 of its casts, the five mana on the rest
    assert 0.61 < give.gives.value < 0.63
    assert 0.698 < _part(give, "creatures removed", "theirs") < 0.708


def test_a_card_with_no_such_payment_has_no_ways() -> None:
    for name in ("Shock", "Deadly Dispute", "Bitter Triumph", "Burst Lightning"):
        assert vr.way_readouts(test_card(name), LIMITED) == ()
    assert ways.other_payment(test_card("Burst Lightning")) is None
    assert trees_for(test_card("Shock"))


def test_a_payment_never_takes_a_spell_below_its_plain_way() -> None:
    # the plain 3 stands, and on the casts that name a Dragon its power is a bite
    # spell's damage (shapes-2): .651 to .663
    plain = _figures("Lightning Strike", "leave")["theirs"]
    assert plain <= _figures("Dragon's Fire", "leave")["theirs"] < 1.05 * plain
    assert ways.other_payment(test_card("Dragon's Fire")) is not None


def test_a_kind_nobody_counted_leaves_the_card_as_it_was() -> None:
    # invariant: "reveal a Kithkin card or pay {3}" is no five-mana 2/2
    stalwart = test_card("Goldmeadow Stalwart")
    ((_way_card, on),) = ways.card_ways(stalwart, LIMITED)
    assert on is LIMITED


def test_any_number_of_permanents_is_no_counted_price() -> None:
    # invariant: phase writes "any number" as its largest count, never a price
    cost = {"type": "Sacrifice", "target": {"type_filters": ["Creature"]}}
    assert ways._price({**cost, "count": 1}) is not None
    assert ways._price({**cost, "count": ANY_NUMBER}) is None


def test_the_readout_reads_an_arm_of_mana_as_the_tuner_does():
    """The readout's removal is ``impact``'s, at the arm's mana (one mana before)."""
    card = test_card("Eaten Alive")
    for board in (im.LIMITED, im.BRAWL):
        shown = [
            f.value
            for fam in vr.card_readout(card, board).families
            for f in fam.figures
            if (f.part, f.unit) == ("theirs", "creatures removed")
        ]
        assert shown == [pytest.approx(im.impact(card, board, "theirs")[0])]


def test_a_cut_is_paid_for_on_the_casts_that_took_it():
    """Hamlet Glutton is cast for five mana only where something is sacrificed: .588 of
    a seen copy pays (.83 of its casts), more than the share of turns it can (.78)."""
    paid = fm.price_paid(test_card("Hamlet Glutton"), im.LIMITED)
    assert paid is not None
    assert paid.value == pytest.approx(0.6015, abs=0.003)  # from the code


def _sacrifices(card: dict, board: im.Board) -> float:
    return im.impact(card, board, "yours", accepts=lb.makes_you_sacrifice)[0]


def _asked(card: dict, board: im.Board) -> list[list]:
    """The sacrifice links the number counts on each way of ``card``, plain first."""
    return [
        [
            link
            for link in im.counted_links(way, share="you")
            if link.route == "sacrifice"
        ]
        for way, _ in ways.card_ways(card, board)
    ]


@pytest.mark.parametrize(
    "name",
    [
        "Rooftop Nuisance",
        "Make Disappear",
        "Light 'Em Up",
        "Dig Up the Body",
        "Grisly Sigil",
        "A Little Chat",
        "Join the Maestros",
        "Rob the Archives",
        "Cut of the Profits",
        "Cut Your Losses",
        "Illicit Shipment",
    ],
)
def test_a_casualty_sacrifice_stands_once_on_the_paid_way(name):
    """No sacrifice without the price, one with it (as often as it is paid, so no
    more than ``yours: paid``), none for the copy."""
    card = test_card(name)
    plain, paid = _asked(card, LIMITED)
    assert not plain
    assert len(paid) == 1
    price = fm.price_paid(card, LIMITED)
    assert price is not None
    assert 0 < _sacrifices(card, LIMITED) < price.value * 1.001
    shown = _figures(name, "leave")
    assert shown["yours: paid"] == pytest.approx(price.value)
    never = _way(name, NEVER)
    assert not _part(never, "permanents of yours")


def test_the_tuner_reads_one_sacrifice_of_rooftop_nuisance():
    # paid on .342 casts of a seen copy
    card = test_card("Rooftop Nuisance")
    assert 0.33 < _sacrifices(card, LIMITED) < 0.347
    assert "yours, if aimed at your own" not in _figures("Rooftop Nuisance", "leave")


def test_a_bargain_and_an_arm_of_mana_give_nothing_on_the_plain_way():
    torch_plain, torch_paid = _asked(test_card("Torch the Tower"), LIMITED)
    assert not torch_plain
    assert len(torch_paid) == 1
    eaten = test_card("Eaten Alive")
    assert _asked(eaten, LIMITED) == [[]]
    assert not _sacrifices(eaten, LIMITED)


def test_a_permanent_copy_is_paid_once():
    """Ob Nixilis, the Adversary: casualty X, which phase writes as casualty 1. The
    creature is given up on the pooled casualty share; the copy is no second reading."""
    card = test_card("Ob Nixilis, the Adversary")
    price = ways.other_payment(card)
    assert price is not None
    assert (price.gives, price.copies) == (True, False)
    assert price.taken == pytest.approx(0.4217, rel=0.01)
    # the Devil it makes kills as often as it dies itself, not at every use
    assert 0.173 < im.impact(card, LIMITED, "theirs")[0] < 0.183
    assert 0.123 < im.impact(card, im.BRAWL, "theirs")[0] < 0.133


def test_a_discard_is_no_arm_of_mana():
    """Lightning Axe's "discard a card or pay {5}": nobody counted the discard, and
    nobody pays five, so the card stands as printed."""
    card = test_card("Lightning Axe")
    assert ways.mana_arm(card) is None
    assert 0.704 < im.impact(card, LIMITED, "theirs")[0] < 0.714
    assert 0.566 < im.impact(card, im.BRAWL, "theirs")[0] < 0.576
