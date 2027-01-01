"""A card's own counts (``links.own_counts``; ADR-0070's amendment "a card's own
counts"): the loader, who sets a line off, the two calls of a number, and that nothing
of it reaches a board that has none. The entries are made up but where "the file" is
read."""

import dataclasses
import hashlib
import importlib
import json
import math
import pkgutil
import sys
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import links as links_package
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import (
    arrivals_impact,
    arriving_bodies,
    body_presence,
    boost_impact,
    draw_impact,
    effect_events_impact,
    faces,
    families,
    fed,
    gates,
    how_often,
    impact,
    life_impact,
    made_body_impact,
    mana_impact,
    mill_impact,
    paid,
    tap_impact,
    trick_impact,
)
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.arrivals_impact import arrival_rows
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_death_links, card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils._analysis.links.ways import card_ways
from mtg_utils._card_ir.trees import trees_for

COUNTED = BOARDS["limited"]
USES, CASTS = (0.1, 0.5, 0.4, 0.2), (0.0, 0.4, 0.3, 0.1)


def _entry(name, mark=None, *, copies=900, **more):
    """A made-up entry of the card: every line of it used :data:`USES`."""
    card = testkit.test_card(name)
    line = {"uses": list(USES), "copies": copies, **more}
    return {
        "name": card["name"],
        "copies": 900,
        "sets": {"AAA": 900},
        "casts": list(CASTS),
        "stay": [[], [1.0, 0.8, 0.5]],
        "lines": {
            one.line: line | {"mark": mark or one.mark, "set_off": one.mark}
            for one in oc.lines(card)
        },
    }


@pytest.fixture
def counted(monkeypatch):
    """Puts entries of the cards named in the file's place."""

    def put(*names, **more):
        cards = {
            testkit.test_card(name)["oracle_id"]: _entry(name, **more) for name in names
        }
        made_up = {"meta": {"least_copies": 500}, "cards": cards}
        monkeypatch.setattr(oc, "table", lambda: made_up)
        return cards

    return put


def _read(card, link, board=COUNTED):
    """``link`` as a number reads it: past its gates, then its own count."""
    return oc.on(card, fed.on(gates.on(link, card), card, board), board)


# ── The loader ───────────────────────────────────────────────────────────────


def test_a_card_without_an_entry_is_not_counted(counted):
    counted("Gorehorn Raider")
    card = testkit.test_card("Carrot Cake")
    assert (oc.of(card), oc.stay(card), oc.use(card, "Carrot Cake|0")) == (None,) * 3


def test_a_keywords_own_unit_has_no_count(counted):
    """Silumgar Butcher's exploit, which phase builds as no ability unit."""
    counted("Silumgar Butcher")
    card = testkit.test_card("Silumgar Butcher")
    assert oc.use(card, "Silumgar Butcher|0") is not None
    assert oc.use(card, "Silumgar Butcher|kw:Exploit") is None


def test_a_cards_casts_and_stay_are_its_entrys(counted):
    counted("Gorehorn Raider")
    card = testkit.test_card("Gorehorn Raider")
    assert oc.of(card) == (
        CASTS,
        900,
        {"AAA": 900},
        "the hand",
        (),
        (),
        (),
        (),
        (),
        None,
    )
    assert oc.stay(card) == ((), (1.0, 0.8, 0.5))


def test_the_arrival_of_a_two_event_line_is_its_casts(counted):
    """Carrot Cake's Rabbit comes "when this artifact enters and when you sacrifice
    it": one count, whose casts are the arrivals and whose rest the sacrifices."""
    counted("Carrot Cake")
    card = testkit.test_card("Carrot Cake")
    gain, enters, given = (oc.use(card, f"Carrot Cake|{n}").uses for n in range(3))
    assert gain == USES
    assert enters == (0.0, 0.4, 0.3, 0.1)
    assert given == pytest.approx((0.1, 0.1, 0.1, 0.1))


def test_the_chapters_of_one_line_share_its_count(counted):
    """The Phasing of Zhalfir, "I, II \u2014 ...": the first comes with the cast."""
    counted("The Phasing of Zhalfir")
    card = testkit.test_card("The Phasing of Zhalfir")
    one, two, three = (oc.use(card, f"The Phasing of Zhalfir|{n}") for n in range(3))
    assert [a + b for a, b in zip(one.uses, two.uses, strict=True)] == pytest.approx(
        USES
    )
    assert one.uses == CASTS
    assert three.uses == USES


def test_a_line_of_few_copies_reads_its_kind(counted):
    counted("Gorehorn Raider", copies=499)
    card = testkit.test_card("Gorehorn Raider")
    assert oc.use(card, "Gorehorn Raider|0") is None
    assert oc.of(card) is not None


def test_a_line_hidden_on_another_way_keeps_its_key(counted):
    """Krosan Tusker with its trigger hidden: its cycling is still the first line."""
    counted("Krosan Tusker")
    card = testkit.test_card("Krosan Tusker")
    hidden = {**card, "oracle_id": card["oracle_id"] + oc.HIDDEN + "0.1"}
    assert oc.use(hidden, "Krosan Tusker|0") == oc.use(card, "Krosan Tusker|0")
    assert oc.use(card, "Krosan Tusker|0").uses == USES


@pytest.mark.parametrize(
    ("name", "views"),
    [
        # an adventurer's two halves, a Room's two doors, a Plan with its last line apart
        ("Bilbo Baggins, Burglar // Take a Glance", ("|front", "|back")),
        ("Meat Locker // Drowned Diner", ("|door ", "|door ")),
        ("Political Triumph", ("|nth front", "|nth back")),
    ],
)
# invariant: only the file's second threshold is new here
def test_a_card_read_by_its_faces_keeps_its_counts(counted, name, views):
    """The families read such a card one face at a time, each a card of its own id."""
    (entry,) = counted(name).values()
    oc.table()["meta"]["own_curve_copies"] = entry["copies"]
    for n, line in enumerate(entry["lines"].values(), start=1):
        line["uses"] = [0.0, n / 10, n / 20, 0.0]
    card = testkit.test_card(name)
    seen = [one.card for one in faces.reads(card, COUNTED)]
    ids = [view["oracle_id"].removeprefix(card["oracle_id"]) for view in seen]
    assert len(ids) == 2
    assert all(map(str.startswith, ids, views))
    held = {
        unit: oc.use(card, unit)
        for tree in trees_for(card)
        for unit in (f"{tree.name}|{n}" for n in range(len(tree.units)))
    }
    assert any(held.values())
    for view in seen:
        for tree in trees_for(view):
            for n in range(len(tree.units)):
                unit = f"{tree.name}|{n}"
                assert oc.use(view, unit) == held[unit]
    assert [oc.of(view) for view in seen] == [oc.of(card)] * 2


# invariant: only the file's second threshold is new here
def test_a_face_with_a_count_carries_it(counted):
    """Bilbo Baggins, Burglar's draw, read on the card and on its permanent alone."""
    (entry,) = counted("Bilbo Baggins, Burglar // Take a Glance").values()
    oc.table()["meta"]["own_curve_copies"] = entry["copies"]
    card = testkit.test_card("Bilbo Baggins, Burglar // Take a Glance")
    front = faces.reads(card, COUNTED)[0].card
    on_the_card, on_the_face = (
        _read(one, card_draw_links(one)[0]).own_use for one in (card, front)
    )
    assert on_the_face == on_the_card
    assert on_the_face.uses == USES


def test_an_entry_no_unit_answers_is_an_orphan(counted):
    cards = counted("Gorehorn Raider", "Carrot Cake")
    assert oc.orphans() == ()
    lines = cards[testkit.test_card("Carrot Cake")["oracle_id"]]["lines"]
    lines["0|0123456789abcdef"] = next(iter(lines.values()))
    assert oc.orphans() == (("Carrot Cake", "0|0123456789abcdef"),)


# ── Who sets a line off ──────────────────────────────────────────────────────


#: The card of a face named below.
_WHOLE = {
    "Kytheon, Hero of Akros": "Kytheon, Hero of Akros // Gideon, Battle-Forged",
    "Temple of Power": "Ojer Axonil, Deepest Might // Temple of Power",
}


@pytest.mark.parametrize(
    ("unit", "mark"),
    [
        # its own arrival after a fight, its hit, its end step, a tap, mana, a chapter
        ("Gorehorn Raider|0", oc.OWN),
        ("Archon of Cruelty|0", oc.OWN),
        ("Perforating Artist|0", oc.OWN),
        ("Prodigal Sorcerer|0", oc.OWN),
        ("Carrot Cake|0", oc.OWN),
        ("The Phasing of Zhalfir|2", oc.OWN),
        # a creature it had damaged dies
        ("Zurgo Helmsmasher|0", oc.OWN),
        # an opponent's own draw, an opponent's own spell
        ("Orcish Bowmasters|1", oc.OWN),
        ("Cactarantula|0", oc.OWN),
        # a condition on its player's cards, another creature or a kind given up
        ("Pizza Face, Gastromancer|2", oc.CEILING),
        ("Griffin Aerie|0", oc.CEILING),
        ("Skullport Merchant|0", oc.CEILING),
        ("Silumgar Butcher|0", oc.CEILING),
        ("Hedge Whisperer|0", oc.CEILING),
        ("Loan Shark|1", oc.CEILING),
        ("Kotori, Pilot Prodigy|0", oc.CEILING),
        # the same behind the event, where phase wrote it on the instruction
        ("Sanguine Spy|1", oc.CEILING),
        ("Avengers Assemble!|0", oc.CEILING),
        # "if it's your main phase" asks for no card
        ("All-Out Assault|0", oc.OWN),
        # what it is aimed at stands in every deck
        ("Perilous Snare|0", oc.OWN),
        # a price paid as it was cast: a creature, a kind of permanent; mana is its own
        ("Dig Up the Body|1", oc.CEILING),
        ("High Fae Negotiator|1", oc.CEILING),
        ("Mardu Heart-Piercer|0", oc.OWN),
        ("Archangel of Wrath|1", oc.OWN),
        ("Vitu-Ghazi Inspector|1", oc.CEILING),
        ("Leonardo, Leader in Blue|1", oc.CEILING),
        # cards of a kind exiled from the own graveyard, or any three of them
        ("Earthrumbler|0", oc.CEILING),
        ("Say Its Name|1", oc.CEILING),
        ("Mines of Moria|1", oc.OWN),
        # energy the card's own lines bring once, and energy they do not
        ("Solstice Zealot|0", oc.OWN),
        ("Tempest Harvester|0", oc.OWN),
        ("Emissary of Soulfire|0", oc.OWN),
        ("Roil Cartographer|0", oc.CEILING),
        ("Scurry of Gremlins|0", oc.CEILING),
        ("Izzet Generatorium|1", oc.CEILING),
        # an attack this turn; two attackers, a partner by its name, a kind of source
        ("Mardu Hordechief|0", oc.OWN),
        ("Minas Tirith|1", oc.CEILING),
        ("Kytheon, Hero of Akros|1", oc.CEILING),
        ("Mangara, the Diplomat|0", oc.OWN),
        ("Graf Rats|0", oc.CEILING),
        ("Temple of Power|1", oc.CEILING),
        ("Avacyn's Collar|1", oc.CEILING),
        # a price inside the effect is offered as it resolves; in the cost it is asked
        ("Elven Passage|0", oc.OWN),
        ("Chandra, Spark Hunter|0", oc.OWN),
        ("Ronin, Shadow Stalker|1", oc.CEILING),
        # other cards: a spell cast, another entering, life gained, being targeted
        ("Archmage of Runes|0", oc.PRINTED_ONLY),
        ("Fiendish Panda|0", oc.PRINTED_ONLY),
        ("Heartfire Hero|0", oc.PRINTED_ONLY),
        ("Dazzling Angel|0", oc.PRINTED_ONLY),
        ("Seasoned Consultant|0", oc.CEILING),
        ("Basking Broodscale|1", oc.PRINTED_ONLY),
        # energy the card brings exactly enough of; a land given up
        ("Unstable Amulet|0", oc.OWN),
        ("Sprouting Goblin|0", oc.OWN),
        # an opponent's spells ask nothing of the deck
        ("Sandstalker Moloch|0", oc.OWN),
        # aimed at a kind the card itself is: a target is always there, an attacking one
        # and the one that hits "another target creature" too
        ("Manifold Mouse|1", oc.OWN),
        ("Veteran Cathar|0", oc.OWN),
        ("Ulrich's Kindred|0", oc.OWN),
        ("Itzquinth, Firstborn of Gishath|0", oc.OWN),
        # not where it is "another" one, asks for more than the kind, or the card is
        # gone by then: dead, given up as the price, a spell on the stack
        ("Synthesizer Labship|0", oc.CEILING),
        ("Chrome Dome|0", oc.CEILING),
        ("Tough Cookie|0", oc.CEILING),
        ("Venerable Knight|0", oc.CEILING),
        ("Tin-Wing Chimera|0", oc.CEILING),
        ("Crush Underfoot|0", oc.CEILING),
        # "if this creature is tapped" beside a Human or an artifact asked as it resolves
        ("Glimmer Seeker|0", oc.OWN),
    ],
)
def test_who_sets_a_line_off(unit, mark):
    face = unit.partition("|")[0]
    assert oc.mark(testkit.test_card(_WHOLE.get(face, face)), unit) == mark


# invariant: the mark was so before; no test held a surge cost
def test_a_surge_cost_asks_for_another_spell():
    card = testkit.test_card("Reckless Bushwhacker")
    assert oc.mark(card, "Reckless Bushwhacker|0") == oc.CEILING


# invariant: the strictest mark was taken before; no test held it
def test_a_paragraph_has_the_strictest_mark_of_its_units():
    """Up the Beanstalk, "When this enchantment enters and whenever you cast a spell
    with mana value 5 or greater, draw a card": its own arrival and another card's cast
    are one logged line, so no count of it is the card's own."""
    card = testkit.test_card("Up the Beanstalk")
    (line,) = oc.lines(card)
    assert [oc.mark(card, unit) for unit in line.units] == [oc.OWN, oc.PRINTED_ONLY]
    assert line.mark == oc.PRINTED_ONLY


# ── The two calls ────────────────────────────────────────────────────────────


def _one(name, links=card_life_links, at=0):
    card = testkit.test_card(name)
    return card, links(card)[at]


def test_a_counted_line_is_past_its_own_condition(counted):
    """Gorehorn Raider, "Raid \u2014 When this creature enters, if you attacked this
    turn": the log writes the trigger only where you had (CR 603.4), so its gate is
    lifted and the share read for a lifted condition is 1."""
    counted("Gorehorn Raider")
    card, link = _one("Gorehorn Raider")
    before = gates.on(link, card)
    assert link.conditional
    assert before.waits_for
    assert gates.by_turn(link, card, COUNTED)[1](3) < 1
    read = _read(card, link)
    assert (read.waits_for, read.conditional, read.own_use.uses) == ((), False, USES)
    assert gates.by_turn(read, card, COUNTED)[1](3) == 1
    assert gates.lifted(read, card, COUNTED)[1] == 1


def test_a_counted_line_is_past_its_events_row(counted):
    """Archon of Cruelty, "Whenever this creature enters or attacks"."""
    counted("Archon of Cruelty")
    card, link = _one("Archon of Cruelty")
    assert isinstance(link.rate_event, how_often.Event)
    assert _read(card, link).rate_event == ""


def test_what_is_asked_as_it_resolves_stays(counted):
    """Inga Rune-Eyes, "When Inga Rune-Eyes dies, draw three cards if three or more
    creatures died this turn": her death is logged whatever died with her."""
    counted("Inga Rune-Eyes")
    card = testkit.test_card("Inga Rune-Eyes")
    link = next(one for one in card_draw_links(card) if one.conditional)
    read = _read(card, link)
    assert read.own_use.holds
    assert read.conditional or read.waits_for


def test_a_line_of_a_level_is_past_it(counted):
    """Enclave Cryptologist's second {T} line works from level 3 on: a use of it says
    she was there."""
    counted("Enclave Cryptologist")
    card, link = _one("Enclave Cryptologist", card_draw_links)
    assert link.conditional
    assert not _read(card, link).conditional


def test_what_nothing_typed_says_stays_asked(counted):
    """Thornbow Archer, "Whenever this creature attacks, each opponent who doesn't
    control an Elf loses 1 life": its attack is logged whatever they control."""
    counted("Thornbow Archer")
    card, link = _one("Thornbow Archer")
    read = _read(card, link)
    assert read.own_use.holds
    assert read.conditional


def test_every_familys_link_is_read_past_its_line(counted):
    """Defiant Survivor, "Survival \u2014 At the beginning of your second main phase, if
    this creature is tapped, manifest dread": the made body's link too, which has no
    words of its own for what it does not price."""
    counted("Defiant Survivor")
    card = testkit.test_card("Defiant Survivor")
    read = [
        _read(card, link)
        for family in families.FAMILIES
        for side in family.sides
        for link in family.built(card, side)
    ]
    held = [link for link in read if link.own_use is not None]
    assert held
    assert not any(link.conditional or getattr(link, "waits_for", ()) for link in held)


def test_the_count_takes_the_profiles_place(counted):
    counted("Gorehorn Raider")
    card, link = _one("Gorehorn Raider")
    assert oc.level(_read(card, link), ((3, 0.9), (4, 0.9))) == (
        (1, 0.1),
        (2, 0.5),
        (3, 0.4),
        (4, 0.2),
    )


def _asked_and_used(name, links=card_draw_links):
    """What is still asked of the card's first link at its count, and its uses once the
    number has taken that share off."""
    card, link = _one(name, links)
    read = _read(card, link)
    assert read.own_use.holds
    share = gates.by_turn(read, card, COUNTED)[1](3)
    for gate in getattr(read, "waits_for", ()):
        share *= gates.when(gate, 4, COUNTED, "creature")(3)
    return share, sum(n * share for _turn, n in oc.level(read, ()))


def _arrival_removals(card):
    """The removal links of the card's arrival trigger."""
    return [one for one in card_leave_links(card) if one.delivery == "triggered:enters"]


# invariant: true before; its reader now asks a forage's counted chance beside the word
@pytest.mark.parametrize(
    ("name", "links"),
    [
        ("Selfcraft Mechan", card_draw_links),
        ("Treetop Sentries", card_draw_links),
        # "if you do", a pump; "when you do", damage: offers no gate names a wait for
        ("Furyblade Vampire", card_boost_links),
        ("Bullseye, Death Dealer", _arrival_removals),
        # "you may choose", typed only as a choice that is optional
        ("Severance Priest", card_draw_links),
    ],
)
def test_an_offer_is_used_as_often_as_it_is_taken(counted, name, links):
    """Selfcraft Mechan, "you may sacrifice an artifact. When you do, ... draw a card";
    Treetop Sentries, "you may forage. If you do, draw a card": .7 uses a copy, half of
    them taken. Where nobody counted the share, the offer stays asked at what a
    condition is worth."""
    counted(name, uses=[0.0, 0.1, 0.4, 0.2], accepted=0.5)
    assert _asked_and_used(name, links) == (1, pytest.approx(0.35))
    counted(name, uses=[0.0, 0.1, 0.4, 0.2])
    share, used = _asked_and_used(name, links)
    assert share < 1
    assert used == pytest.approx(0.7 * share)


# invariant: as on the base; the shortest mend of the test above would lift this too
def test_a_share_lifts_no_condition_that_follows_no_offer(counted):
    """The Misty Mountains Cold, "if you control four or more Treasures, sacrifice this
    Saga. If you do, create a 6/6 red Dragon": it offers nothing to take or leave."""
    counted("The Misty Mountains Cold", accepted=0.5)
    card = testkit.test_card("The Misty Mountains Cold")
    dragons = [
        link
        for link in card_token_body_links(card)
        if _read(card, link).own_use is not None and link.conditional
    ]
    assert dragons
    assert all(_read(card, link).conditional for link in dragons)


def test_a_ceiling_brings_a_reading_down_and_never_up(counted):
    """Colossal Majesty, "At the beginning of your upkeep, if you control a creature
    with power 4 or greater, draw a card": the count, 1.2 uses a copy, bounds our
    reading, and its gate stays on it."""
    counted("Colossal Majesty")
    card, link = _one("Colossal Majesty", card_draw_links)
    before, read = gates.on(link, card), _read(card, link)
    assert read == dataclasses.replace(before, own_use=read.own_use)
    assert before.waits_for
    low, high = ((3, 0.4), (5, 0.4)), ((3, 2.0), (5, 0.4))
    assert oc.level(read, low) is low
    assert dict(oc.level(read, high)) == pytest.approx({3: 1.0, 5: 0.2})
    # the share the number still takes off is its own: 2.4 uses, half of them, are 1.2
    assert oc.level(read, high, lambda _turn: 0.5) is high


def test_a_ceiling_is_raised_where_its_holders_have_less(counted):
    counted("Colossal Majesty", ceiling_times=1.5)
    card, link = _one("Colossal Majesty", card_draw_links)
    lifted = oc.level(_read(card, link), ((3, 2.0), (5, 0.4)))
    assert sum(n for _turn, n in lifted) == pytest.approx(1.8)


# invariant: a card's own line comes up to its lower bound, as before
@pytest.mark.parametrize(
    ("name", "links"),
    [("Gorehorn Raider", card_life_links)],  # its own arrival
)
def test_a_line_the_log_lists_short_brings_a_reading_up_and_never_down(
    counted, name, links
):
    """1.2 uses a copy, at least: .8 of ours come up to it on our own turns, 2.4 stand;
    what is asked of the link stays asked."""
    counted(name, mark=oc.AT_LEAST)
    card, link = _one(name, links)
    before, read = fed.on(gates.on(link, card), card, COUNTED), _read(card, link)
    assert read == dataclasses.replace(before, own_use=read.own_use)
    low, high = ((3, 0.6), (5, 0.2)), ((3, 2.0), (5, 0.4))
    assert dict(oc.level(read, low)) == pytest.approx({3: 0.9, 5: 0.3})
    assert oc.level(read, high) is high
    # half of ours is still taken off: 1.2 is .6 then, and comes up to it
    assert dict(oc.level(read, ((3, 1.2),), lambda _turn: 0.5)) == pytest.approx(
        {3: 2.4}
    )
    # nothing of ours: the count's own turns
    assert dict(oc.level(read, ())) == pytest.approx({1: 0.1, 2: 0.5, 3: 0.4, 4: 0.2})
    assert oc.level(read, (), lambda _turn: 0) == ()


@pytest.mark.parametrize(
    ("name", "links", "set_off"),
    [
        # its player's other spells; a condition on what else they have
        ("Archmage of Runes", card_draw_links, oc.PRINTED_ONLY),
        ("Colossal Majesty", card_draw_links, oc.CEILING),
    ],
)
def test_a_lower_bound_lifts_no_line_that_is_not_the_cards_own(
    counted, name, links, set_off
):
    counted(name, mark=oc.AT_LEAST)
    card, link = _one(name, links)
    read = _read(card, link)
    assert read.own_use.set_off == set_off
    for profile in (((3, 0.6), (5, 0.2)), ((3, 2.0), (5, 0.4)), ()):
        assert oc.level(read, profile) is profile


def test_a_lower_bound_counts_what_was_taken(counted):
    """Selfcraft Mechan's offer, taken in half of its 1.2 uses: .6 at least."""
    counted("Selfcraft Mechan", mark=oc.AT_LEAST, accepted=0.5)
    card, link = _one("Selfcraft Mechan", card_draw_links)
    raised = oc.level(_read(card, link), ((3, 0.1),))
    assert dict(raised) == pytest.approx({3: 0.6})


@pytest.mark.parametrize(
    ("more", "word"),
    [
        ({}, "own"),
        ({"listed": 0.65}, "own, 0.65 of it listed: the log lists such triggers short"),
        (
            {"listed": None},
            "own, by its events: the log lists such triggers short",
        ),
        ({"mark": oc.AT_LEAST}, "at least: the log lists such triggers short"),
    ],
)
def test_a_count_says_what_the_log_left_out(counted, more, word):
    counted("Gorehorn Raider", **more)
    card, link = _one("Gorehorn Raider")
    assert _read(card, link).own_use.word == word


# invariant: a line nothing was logged of keeps its kind's reading, as before
def test_a_silent_line_changes_nothing(counted):
    counted("Archmage of Runes", mark=oc.SILENT)
    card, link = _one("Archmage of Runes", card_draw_links)
    profile = ((3, 2.0),)
    read = _read(card, link)
    assert read == fed.on(gates.on(link, card), card, COUNTED)
    assert oc.level(read, profile) is profile


@pytest.mark.parametrize(("times", "most"), [(1, 1.2), (1.5, 1.8)])
def test_a_line_other_cards_set_off_comes_down_and_never_up(counted, times, most):
    """Archmage of Runes, "Whenever you cast an instant or sorcery spell, draw a card":
    the decks that hold it are built round it, so no average deck does more; what they
    add is its fit, so ours is not raised to them."""
    counted("Archmage of Runes", ceiling_times=times)
    card, link = _one("Archmage of Runes", card_draw_links)
    read = _read(card, link)
    assert (read.own_use.mark, read.waits_for) == (oc.PRINTED_ONLY, link.waits_for)
    low, high = ((3, 0.4),), ((3, 1.0), (5, 2.0))
    assert oc.level(read, low) is low
    assert _all(oc.level(read, high)) == pytest.approx(most)


def _links_of_the_package():
    for module in pkgutil.iter_modules(links_package.__path__):
        held = importlib.import_module(f"{links_package.__name__}.{module.name}")
        for one in vars(held).values():
            if dataclasses.is_dataclass(one) and one.__module__ == held.__name__:
                names = {f.name for f in dataclasses.fields(one)}
                if {"conditional", "delivery"} <= names:
                    yield one, names


def test_every_familys_link_can_carry_its_count():
    bare = [one for one, names in _links_of_the_package() if "own_use" not in names]
    # a payment no family has a link of is asked by its unit, never by a link's count
    assert bare == [paid.Asked]


# ── The file ─────────────────────────────────────────────────────────────────

#: sha256 of data/own_counts.json, written by ``impact/counts-file-3/by-deck/attach.py``
#: and, for what a card hands to its bearer, ``impact/granted-lines/attach.py``, then
#: ``impact/mend-popular-gaps/write_down.py`` (``casts_down``) and ``write_done.py``,
#: ``impact/own-casts-2/build.py`` (``casts_again``, ``casts_warped``),
#: ``impact/mend-judged-top-price/write_hands.py`` (``drawn``, ``hand_given``) and
#: ``write_mantle.py`` (Lunarch Mantle's ``handed``), ``impact/own-shares/add_still.py``
#: (``still``), ``impact/unread-shapes-unsized/write_sizes.py`` (``sizes``, ``met``),
#: ``impact/mend-judged-top-often/write_shares.py`` (``second``,
#: ``followed``, ``size``, ``hand`` and two offers' ``accepted``), last
#: ``impact/ceilings/write_scale.py`` (``average``, the marks it leaves ``own``),
#: ``impact/mend-next-86/write_met.py`` (three lines' ``met``), and
#: ``impact/mend-unread-top-parser-2/write_ransom.py`` (Hold for Ransom's ``handed``),
#: and ``impact/own-scale-1/write.py`` (whose a line of an event nobody read is) and ``write_scale`` again (mend-own-scale-1:
#: the attack lines whose target asks for something)
#: and last ``impact/open-top-3d/write.py`` (``casts_half``, ``half_followed``, ``yours_lost``)
FILE_SHA256 = "7560d2726769f01df8dfc0dec66dc92a87a3a4486bd14dcdd98ee8bccdf92302"


def test_a_mark_of_the_count_itself_keeps_who_sets_the_line_off():
    """The file says it, since a number may not ask the lists of what a card asks of its
    deck: 236 lower bounds, 38 of them the card's own (twelve that your attack sets
    off among them, G807), and 23 lines never logged."""
    rows = [n for card in oc.table()["cards"].values() for n in card["lines"].values()]
    itself = [n for n in rows if n["mark"] in (oc.AT_LEAST, oc.SILENT)]
    assert all(n["set_off"] in oc.MARKS for n in itself)
    # a line whose players have no more of what it asks for than anyone is read as own
    beside = {
        (n["mark"], n["set_off"])
        for n in rows
        if n["mark"] in oc.MARKS and "set_off" in n
    }
    assert beside == {(oc.OWN, oc.CEILING)}
    bounds = [n["set_off"] for n in itself if n["mark"] == oc.AT_LEAST]
    # (one fewer since Reaper's Talisman's attacks alone are counted by what they do)
    assert (len(itself), len(bounds), bounds.count(oc.OWN)) == (258, 236, 38)


def test_the_file_is_pinned():
    held = files("mtg_utils").joinpath("data/own_counts.json").read_bytes()
    assert hashlib.sha256(held).hexdigest() == FILE_SHA256


@pytest.mark.parametrize("name", ["Craterhoof Behemoth", "Ureni, the Song Unending"])
def test_casts_the_logs_lose_are_no_casts(name):
    """The logs hold no record of the turn it is cast on, so its own .08 and .19 are what
    is left: it is cast as a creature of eight mana is, on .503 of the copies seen."""
    card = testkit.test_card(name)
    assert oc.of(card) is None
    ((_way, board),) = card_ways(card, COUNTED)
    rows = arrival_rows(card, board)
    assert 0.47 < sum(share for _turn, share in rows) < 0.54


@pytest.mark.parametrize(
    ("name", "links", "uses"),
    [
        # its arrival; an offer taken in .198 of its uses; an ability beside a kicker
        ("Gorehorn Raider", card_life_links, 0.683),
        ("Furyblade Vampire", card_boost_links, 0.5095),
        ("Sprouting Goblin", card_draw_links, 0.6657),
    ],
)
def test_the_file_answers_on_limited_and_on_no_other_board(name, links, uses):
    card, link = _one(name, links)
    read = _read(card, link)
    assert sum(n for _turn, n in oc.level(read, ())) == pytest.approx(uses, abs=0.001)
    for board in (BRAWL, COMMANDER):
        other = _read(card, link, board)
        assert other.own_use is None


def _all(profile):
    return sum(n for _turn, n in profile)


# invariant: a second face's line is asked at the second face
def test_a_second_faces_line_is_its_own():
    """Order of the Mirror's back shrinks whoever blocks it: .153 times a copy; the
    front's price to turn it over is paid .48 times."""
    card = testkit.test_card("Order of the Mirror // Order of the Alabaster Host")
    back, front = "Order of the Alabaster Host|0", "Order of the Mirror|0"
    assert sum(oc.use(card, back).uses) == pytest.approx(0.153, abs=0.001)
    assert sum(oc.use(card, front).uses) == pytest.approx(0.481, abs=0.001)
    card, link = _one(card["name"], card_death_links)
    assert _all(oc.level(_read(card, link), ())) == pytest.approx(0.153, abs=0.001)


@pytest.mark.parametrize(
    ("name", "links", "listed", "taken"),
    [
        # attack 1.28 and .79 times a copy, of which the log lists .65 and .67; the
        # offer is taken in .31 and in .48 of the attacks
        ("Nimble Hobbit", card_tap_links, 0.648, (0.38, 0.42)),
        ("Old Man Willow", card_death_links, 0.674, (0.37, 0.42)),
    ],
)
def test_a_plain_attack_line_counts_its_creatures_attacks(name, links, listed, taken):
    """The uses times the share taken are the "when you do" the log holds: .40 and .38
    a copy before the scaling to an average game."""
    card, link = _one(name, links)
    read = _read(card, link)
    assert read.own_use.listed == listed
    assert taken[0] < _all(oc.level(read, ())) < taken[1]


@pytest.mark.parametrize(
    ("name", "unit", "listed", "taken"),
    [
        # "whenever you attack": the log's uses over the share it lists in the set
        ("Riddle Gate Gargoyle", 1, (0.75, 0.82), (0.51, 0.58)),
        ("Guide of Souls", 1, (0.79, 0.86), (0.85, 1.02)),
    ],
)
def test_a_line_listed_short_is_raised_and_its_offer_is_not(name, unit, listed, taken):
    use = oc.use(testkit.test_card(name), f"{name}|{unit}")
    assert listed[0] < use.listed < listed[1]
    assert taken[0] < sum(use.uses) * use.accepted < taken[1]


@pytest.mark.parametrize(
    ("name", "family", "takes"),
    [
        # 1.587 attacks a copy; two cards or more drawn on .69 of those turns, on .17
        # of the like turns without one: .63 of the offers taken
        ("Vampire Gourmand", "card draw", (0.85, 1.05)),
        # 1.145 a copy, .44 taken (each Clue given up is one not cracked)
        ("Benthic Criminologists", "card draw", (0.4, 0.55)),
        # 1.004 a copy, .84 taken, three life each
        ("West Wind Avatar", "life", (2.2, 2.65)),
    ],
)
def test_an_offer_is_taken_as_often_as_what_it_gives_is_seen(name, family, takes):
    """No list holds that a permanent was given up where a token or a land was: the
    share is counted by what the taken offer does (:meth:`Use.taken`)."""
    read = value_readout.card_readout(testkit.test_card(name), COUNTED)
    got = [
        figure.value
        for row in read.families
        for figure in row.figures
        if (row.family, figure.part) == (family, "yours")
    ]
    assert len(got) == 1
    assert takes[0] < got[0] < takes[1]


@pytest.mark.parametrize(
    ("name", "links", "word"),
    [
        ("Hei Bai, Spirit of Balance", card_death_links, "carried"),
        ("Mica, Reader of Ruins", card_effect_event_links, "LOW"),
        ("Benthic Criminologists", card_draw_links, ""),
    ],
)
def test_a_share_that_is_not_the_lines_own_says_so(name, links, word):
    """No list of the log holds a counter put on or a spell copied."""
    card, link = _one(name, links)
    said = oc.said(card, link, COUNTED)
    assert " of it taken" in said
    assert ("carried" in said, "LOW" in said) == (word == "carried", word == "LOW")


def test_an_average_decks_rate_below_the_holders_own_stays_and_the_count_is_said():
    """Bloodbriar, "Whenever you sacrifice another permanent": its line went off .51
    times a copy in the decks that hold it, all of them by other cards; the average deck
    gives up .14 permanents while it is out, and a copy in it grows no more than that."""
    (row,) = (
        one
        for one in value_readout.card_readout(
            testkit.test_card("Bloodbriar"), COUNTED
        ).families
        if one.family == "boosts"
    )
    (placed,) = (f for f in row.figures if f.part == "counters placed")
    assert 0.11 < placed.value < 0.15
    for figure in row.figures:
        (said,) = (word for word in figure.words if word.startswith("counted: "))
        assert said.startswith("counted: 0.51 a copy")
        assert "printed only" in said


@pytest.mark.parametrize(
    ("name", "links"),
    [
        ("Gimli, Mournful Avenger", card_boost_links),
        ("Monastery Mentor", card_body_links),
    ],
)
def test_a_line_nobody_can_raise_leaves_another_cards_line_as_read(name, links):
    """Deaths of others in LTR, spells cast in KTK: no plain line tells the share, the
    count is a lower bound, and the decks that hold the card are built round it."""
    card, link = _one(name, links)
    read = _read(card, link)
    assert (read.own_use.mark, read.own_use.set_off) == (oc.AT_LEAST, oc.PRINTED_ONLY)
    assert 0.4 < sum(read.own_use.uses) < 0.8
    for profile in (((4, 0.1),), ((4, 2.0),), ()):
        assert oc.level(read, profile) is profile


@pytest.mark.parametrize(
    ("name", "casts", "zones"),
    [
        # plotted; exiled by its own ability; a Siege, which the log hardly casts
        ("Loan Shark", 0.7245, "the hand, or exile later"),
        ("Glamorous Outlaw", 0.5913, "the hand, or exile later"),
        (
            "Invasion of Zendikar // Awakened Skyclave",
            0.8516,
            "its copies that left the hand and were not discarded",
        ),
        ("Gorehorn Raider", 0.7422, "the hand"),
    ],
)
def test_the_casts_say_from_where(name, casts, zones):
    own = oc.of(testkit.test_card(name))
    assert own.cast_from == zones
    assert sum(own.casts) == pytest.approx(casts, abs=0.001)


def test_no_copy_is_cast_twice():
    held = json.loads(files("mtg_utils").joinpath("data/own_counts.json").read_text())
    assert max(sum(e.get("casts", ())) for e in held["cards"].values()) <= 1 + 1e-9
    assert sum("cast_from" in e for e in held["cards"].values()) > 1


def test_a_stay_is_of_the_front_that_came():
    """An enchantment whose back is a land: of the copies cast on turn 3, .957 are out at
    its end; a land its back was played as is no arrival of the front."""
    card = testkit.test_card("Strength of the Harvest // Haven of the Harvest")
    assert [oc.stay(card)[turn][0] for turn in (2, 3)] == [0.957, 0.948]


# invariant: the card of the example is another, the reading is the one of before
def test_two_counted_mana_lines_of_a_card_both_happened(counted):
    """Warped Tusker makes a token for mana as it is cast, or is cycled for a land: uses
    counted apart are shares of the same copies and add; our own readings are
    alternatives."""
    name = "Warped Tusker"
    card = testkit.test_card(name)
    links = mana_impact.counted_links(card)
    (entry,) = counted(name, mark=oc.OWN).values()
    for n, line in enumerate(entry["lines"].values(), 1):
        line["uses"] = [0.1 * n]
    for board, worth in ((COUNTED, 2.0), (LIMITED, 1.0)):
        _scored, total = mana_impact.links_combined(
            links, lambda _link: 1.0, lambda _link: (1.0, None), board, card
        )
        assert total == worth


def test_a_ceiling_on_a_maker_holds_its_condition_and_not_its_offer(counted):
    """Death-Priest of Myrkul, "if a creature died this turn, you may pay {1}": logged .4
    times, on turns a creature died on, and paid for in .7 of them, whatever share of the
    turns a creature dies on."""
    card = testkit.test_card("Death-Priest of Myrkul")
    counted("Death-Priest of Myrkul", mark=oc.CEILING, uses=[0, 0, 0, 0.2, 0.2])
    (link,) = card_body_links(card)
    made = math.fsum(n for _t, n in impact.body_use_turns(card, link, COUNTED))
    assert made == pytest.approx(0.4 * 0.7)


def test_a_put_as_the_card_enters_is_capped_by_its_count(counted):
    """Extraction Specialist returns a creature card as it enters: under a ceiling of .1
    uses a copy no more come, by the link alone, whoever asks."""
    card = testkit.test_card("Extraction Specialist")
    counted("Extraction Specialist", mark=oc.CEILING, uses=[0.0, 0.1])
    (link,) = [one for one in card_enter_links(card) if one.from_zone == "graveyard"]
    came = [
        arrivals_impact.link_arrivals(link, card, board).events.yours_creature
        for board in (COUNTED, LIMITED)
    ]
    assert 0.03 < came[0] <= 0.1
    assert came[1] > 0.35


# ── The second board ─────────────────────────────────────────────────────────


def test_limited_is_handed_out_with_the_counts_on():
    """``LIMITED`` itself has none, and what other boards borrow is read on it."""
    assert not LIMITED.own_counts
    assert COUNTED == dataclasses.replace(LIMITED, own_counts=True) != LIMITED
    assert not any(board.own_counts for board in (BRAWL, COMMANDER))
    assert body_presence.measured_board() is LIMITED


#: A spell, a creature with a {T} ability, a card that discards; one that taps, one that
#: mills, one with an event of no number of its own, one that empties graveyards, one
#: that comes back, one that pays to be a creature, one whose ability costs less.
CARDS = (
    "Snakeskin Veil",
    "Krenko, Mob Boss",
    "Rubble Rouser",
    "Floodpits Drowner",
    "Syr Konrad, the Grim",
    "Lyev Skyknight",
    "Restless Cottage",
    # one that kills with itself as the price, one that takes a creature, one that
    # counters
    "Cathar Commando",
    "Possession Engine",
    "Hope-Ender Coatl",
    "Reassembling Skeleton",
    "Invasion Submersible",
    "Plate Armor",
    # counters bought for its own body, and a boost beside a destruction
    "Disowned Ancestor",
    "Deconstruction Hammer",
)


def _forget():
    """Every figure and table this process holds."""
    for name, module in list(sys.modules.items()):
        if name.startswith("mtg_utils._analysis"):
            for held in list(vars(module).values()):
                if callable(getattr(held, "cache_clear", None)):
                    held.cache_clear()


def _figures(board):
    _forget()
    return {
        (name, family.name, figure.part, n): figure.value
        for name in CARDS
        for family in (*families.FAMILIES, *families.CARD_FAMILIES)
        if family.read is not None
        for n, figure in enumerate(
            families.figures_of(family, testkit.test_card(name), board, None)
        )
    }


# invariant: a card's own count reaches no board that has none
def test_no_own_count_reaches_another_board(counted):
    boards = (BRAWL, COMMANDER, LIMITED)
    before = [_figures(board) for board in boards]
    assert all(before)
    counted(*CARDS, mark=oc.OWN)
    for name in CARDS:
        card = testkit.test_card(name)
        assert oc.of(card) is not None
        for link in card_draw_links(card):
            assert oc.on(card, link, COUNTED) != link
            assert all(oc.on(card, link, board) is link for board in boards)
    assert [_figures(board) for board in boards] == before


#: Where a number asks how often a card is cast, is out or is used, with the board's
#: place among the arguments: what a card's own counts will move.
NECKS = {
    (impact, "cast_turns"): 1,
    (impact, "turn_weights"): 1,
    (impact, "from_turn"): 1,
    (body_presence, "arrival_turns"): 1,
    (impact, "use_turns"): 2,
    (trick_impact, "uses"): 2,
    (draw_impact, "card_use_turns"): 2,
    # the families that read the counts themselves
    (life_impact, "counted_uses"): 2,
    (life_impact, "card_use_turns"): 2,
    (tap_impact, "_profile"): 2,
    (mill_impact, "_profile"): 2,
    (effect_events_impact, "_uses"): 2,
    (impact, "body_use_turns"): 2,
    (made_body_impact, "use_profile"): 2,
    (arrivals_impact, "_once"): 2,
    (arriving_bodies, "returns"): 3,
    (mana_impact, "used"): 2,
    (boost_impact, "_profile"): 2,
}


def _lowered(real, at):
    """``real``, three tenths lower on a board with the own counts on."""

    def read(*args, **more):
        got = real(*args, **more)
        board = args[at] if len(args) > at else more["board"]
        if not board.own_counts:
            return got
        if got and isinstance(got[-1], bool):  # uses, and whether once a copy
            return tuple((t, n * 0.7) for t, n in got[0]), *got[1:]
        return tuple((t, n * 0.7) for t, n in got)

    return read


# invariant: what another board borrows of limited's is read without the own counts,
# whichever family reads its uses by them
def test_no_reader_borrows_a_counted_figure(monkeypatch):
    """Every neck read with the counts on comes back lower, as a count would move it:
    limited's figures move, no other board's does."""
    boards = (BRAWL, COMMANDER, LIMITED)
    before = [_figures(board) for board in boards]
    counted_before = _figures(COUNTED)
    for (home, name), at in NECKS.items():
        real = getattr(home, name)
        for module in list(sys.modules.values()):
            if getattr(module, "__name__", "").startswith(links_package.__name__) and (
                vars(module).get(name) is real
            ):
                monkeypatch.setattr(module, name, _lowered(real, at))
    assert [_figures(board) for board in boards] == before
    assert _figures(COUNTED) != counted_before


@pytest.mark.parametrize(
    ("name", "uses"),
    [
        ("Friendly Ghost", 0.881),
        ("Floodpits Drowner", 0.848),
        ("Fear of Abduction", 0.614),
        ("Fear of Impostors", 0.570),
    ],
)
def test_a_copy_that_lay_face_down_arrived_on_no_line(name, uses):
    """DSK manifests cards face down under their own names (CR 708.2a, 708.3): the
    enters line counts the arrivals of the copies that were cast or came face up."""
    card = testkit.test_card(name)
    counted = [oc.use(card, unit) for line in oc.lines(card) for unit in line.units]
    assert max(sum(use.uses) for use in counted if use) == pytest.approx(
        uses, abs=0.002
    )


@pytest.mark.parametrize(
    ("name", "listed", "uses"),
    [
        ("Zombie Ogre", 0.948, 0.632),
        ("Skeletal Swarming", 0.948, 2.000),
    ],
)
def test_a_step_no_line_of_its_set_tells_takes_the_share_of_all_sets(
    name, listed, uses
):
    """AFR's end step: no plain line of the set tells it, and AFR lists other kinds
    short, so the listed uses are raised by the end step's share over all sets."""
    card = testkit.test_card(name)
    (line,) = [
        use
        for one in oc.lines(card)
        for unit in one.units[:1]
        if (use := oc.use(card, unit)) and use.listed == listed
    ]
    assert sum(line.uses) == pytest.approx(uses, abs=0.002)


@pytest.mark.parametrize(
    ("name", "uses", "listed"),
    [
        # "your second spell each turn", on a turn of either player
        ("Kraum, Violent Cacophony", 1.145, 0.593),
        ("Saruman the White", 0.721, 0.894),
        ("Firja, Judge of Valor", 0.516, 0.942),
        # two copies trigger twice, and the log then lists neither
        ("Razzle-Dazzler", 1.290, 0.565),
        # "whenever you attack with three or more creatures": .812, at the average
        # deck's .946 of such attacks (G807)
        ("Seasoned Consultant", 0.768, 0.676),
    ],
)
def test_a_line_the_board_tells_is_counted_by_its_event(name, uses, listed):
    card = testkit.test_card(name)
    (use,) = [oc.use(card, line.units[0]) for line in oc.lines(card)]
    assert (sum(use.uses), use.listed) == pytest.approx((uses, listed), abs=0.002)


def test_the_file_says_why_the_log_is_short():
    head = oc.table()["meta"]["short"]
    assert "both left out, one alone is listed" in head
    assert "a copy that lay face down is no arrival" in head
