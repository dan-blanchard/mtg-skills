"""Effects beside a counted one that nobody answered for (ADR-0070's amendment "the
silent halves of the most played lines"). Each range stands round the sum its comment
shows, worked by hand from limited's pinned inputs and the card's own logged uses before
the code was asked, a tenth to a fifth either way."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import tap_impact as ti
from mtg_utils._analysis.links.boosts import boost_links, folded_keywords
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]

KILLED = "theirs, killed by a trick"
KEPT = "yours, kept by a trick"
FOUGHT = "yours: your creature in the fight"


def figure(it: dict, family: str, part: str) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(it, LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


def lines(it: dict) -> list[ac.Ability]:
    return ac.classify(card_row(it, LIMITED))


def unanswered(it: dict) -> set[str]:
    """The effects of a card nobody answers for, its wholly unread lines by their
    group."""
    out = {name for a in lines(it) for name in a.silent}
    return out | {a.group for a in lines(it) if a.cls in (ac.E, ac.Z)}


# ── numbers ───────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("it", "family", "part", "low", "high"),
    [
        # +1/+1 beside a -1/-1: .774 casts by its own log, a one-mana trick's fights
        # won .044 and creatures kept .126 a copy at .715 casts, times 1.083
        (test_card("Skulduggery"), "boosts", KILLED, 0.040, 0.057),
        (test_card("Skulduggery"), "boosts", KEPT, 0.115, 0.160),
        # the same two halves on two targets of .843 casts: times 1.179
        (test_card("Dissection Practice"), "boosts", KEPT, 0.125, 0.175),
        # a +2/+2 of a creature entering at four mana is .331; two mana later, and one
        # at six is cast by fewer
        (test_card("Gurmag Rakshasa"), "boosts", "yours", 0.28, 0.36),
        # .673 casts, a turn with an attack .80 to .85 so late
        (
            test_card("Arrow Storm"),
            "effect events",
            "AddRestriction: theirs",
            0.50,
            0.60,
        ),
        # about 1.2 other spells on the turn it is cast (.9, .23 and .03 for one, two
        # and three), two counters each, on a 2/2 of about 5.05
        (test_card("Outlaw Stitcher"), "creature tokens' bodies", "yours", 7.7, 9.4),
        # a 4/4 back in one fight of eight (.125), .8 fights a copy
        (test_card("Faunsbane Troll"), "removal", FOUGHT, 0.08, 0.12),
        # .672 casts of about 3.1 cards in hand: as many drawn, and a quarter of those
        # exiled never played
        (test_card("Hex Magic"), "card draw", "yours", 1.3, 1.8),
        # .467 casts at eight mana on 2.4 to 2.6 creatures of theirs
        (test_card("Overwhelming Forces"), "card draw", "yours", 1.0, 1.4),
        # about .6 casts on 2.4 to 2.7 creatures of theirs and 1.9 to 2.1 of yours
        (test_card("Fumigate"), "life", "yours", 2.6, 3.7),
        # 1.17 discards a copy, one card type in each at the least
        (
            test_card("Kefka, Court Mage // Kefka, Ruler of Ruin"),
            "card draw",
            "yours",
            1.0,
            1.35,
        ),
        # 1.57 scries a copy, one free cast three times in four with a spell among the
        # two the scry saw (.82): .97, beside the scry's own .75
        (test_card("Planetarium of Wan Shi Tong"), "card draw", "yours", 1.6, 1.85),
        # .90 attacks, half of them with mana left, a spell on top .575
        (test_card("The Belligerent"), "card draw", "yours", 0.21, 0.30),
        # turned up .31 times, two in three with a spell there to counter, cast three
        # times in four: .16, LOW (a logged use has its spell; about .23)
        (test_card("Kheru Spellsnatcher"), "card draw", "yours", 0.13, 0.19),
        # .44 uses, half cast the same turn, an instant or sorcery in their graveyard
        # two times in three
        # .44 uses logged, .942 of them in the average deck, half the spells cast
        (test_card("Nita, Forum Conciliator"), "card draw", "yours", 0.16, 0.24),
        # .5515 arrivals: a card to the hand on eleven faces of twenty, a quarter of
        # one, on top of the library, on nine
        (test_card("Aberrant Mind Sorcerer"), "card draw", "yours", 0.33, 0.40),
        # .62 arrivals, a spell there .6 of the time: LOW there (a logged use has its
        # target), HIGH by the spell that comes back as it leaves; about .34 net
        (test_card("Spell Queller"), "counterspells", "measured", 0.31, 0.44),
        # .719 uses of the -2, a creature that flies for good about 2.45 points, beside
        # the counters' 2.29
        (test_card("Archangel Elspeth"), "boosts", "yours", 3.5, 4.6),
        # a 3/2 with crew 1: on turn four its 3.6 points less the 1.8 of the creature
        # tapped to crew it, nine turns in ten, and so on to the game's end
        (
            test_card("Mu Yanling, Wind Rider"),
            "creature tokens' bodies",
            "yours",
            2.6,
            3.8,
        ),
        # 1.90 logged attacks a copy, whichever mode it chose, an attacker there on .95:
        # 1.80 counters, at the two points a counter and its menace had before
        (test_card("Hollowmurk Siege"), "boosts", "yours", 3.1, 3.9),
        # .608 casts, 1.1 to 1.3 other spells the turn it is cast, a copy each
        (test_card("Amphibian Downpour"), "effect events", "Storm: yours", 0.55, 0.80),
        # 2.8 end steps a copy, a planeswalker out on one in a hundred
        (
            test_card("Brokers Ascendancy"),
            "effect events",
            "PutCounter/loyalty: yours",
            0.015,
            0.05,
        ),
    ],
)
def test_the_other_half_of_a_line_has_its_own_number(it, family, part, low, high):
    assert low < figure(it, family, part) < high


def test_a_creature_too_big_to_die_in_a_fight_gives_up_little_or_nothing():
    """Creatures of six power or more are one in fifty, and a 10/10 meets none."""
    ulrich = test_card("Ulrich of the Krallenhorde // Ulrich, Uncontested Alpha")
    assert 0 < figure(ulrich, "removal", f"turned over: {FOUGHT}") < 0.02
    assert figure(test_card("The Tarrasque"), "removal", FOUGHT) == 0


# ── lines a learned kind, or a true word, answers for ─────────────────────────────


@pytest.mark.parametrize(
    "it",
    [
        # the exile of the card itself, and its return with the other face up
        test_card("Jace, Vryn's Prodigy // Jace, Telepath Unbound"),
        # the cards drawn for those exiled from a hand are given back
        test_card("The End"),
        test_card("Test of Talents"),
        # "it" is the card its own trigger watches
        test_card("Cactuar"),
        test_card("Rancor"),
        # the token's haste, for the turn it stays
        test_card("Kindred Charge"),
        # any number of spells countered at once
        test_card("Mindbreak Trap"),
        # the explores another card makes
        test_card("Nicanzil, Current Conductor"),
        # an emblem's own text is what it hands out
        test_card("Kaito, Cunning Infiltrator"),
        # an Equipment put into play on a creature
        test_card("Magnetic Snuffler"),
        # who stations, or crews, with more than its power
        test_card("Tapestry Warden"),
        # fuse: another way to cast the two halves, said once
        test_card("Far // Away"),
        # lands tapped in your own turn untap before their controller's
        test_card("Jill, Shiva's Dominant // Shiva, Warden of Ice"),
        # a spell its owner may cast again
        test_card("Aven Interrupter"),
    ],
    ids=lambda it: it["name"],
)
def test_every_effect_of_the_line_is_answered_for(it):
    silent = unanswered(it)
    assert not {s for s in silent if s in SAID or s.startswith(GROUPS)}, silent


#: What stood unanswered on these cards.
SAID = frozenset(
    {
        "ChangeZone/Battlefield",
        "Draw",
        "Bounce",
        "GenericEffect/AddKeyword",
        "Attach",
        "SetTapState",
        "Token",
    }
)
#: The groups of the lines nobody read at all.
GROUPS = (
    "keyword:Explore",
    "keyword:Fuse",
    "static:Continuous/AddStaticMode",
    "effect:CreateEmblem",
    "effect:ChangeZone",
    "effect:Bounce",
)


def test_lands_tapped_in_your_own_turn_say_why_they_count_nothing():
    """CR 502.3: they untap in their controller's next untap step."""
    row = card_row(test_card("Jill, Shiva's Dominant // Shiva, Warden of Ice"), LIMITED)
    said = {link["why"] for unit in row["units"] for link in unit["links"]}
    assert ti.UNTAPS_FIRST in said


# ── what must not come along ──────────────────────────────────────────────────────


# invariant: the token's size is the Equipment's, its count the creature count's
@pytest.mark.parametrize("it", [test_card("Mandibular Kite"), test_card("Drossclaw")])
def test_a_token_made_to_carry_its_maker_stays_answered(it):
    assert "Token" not in unanswered(it)


def test_only_the_look_the_cast_is_taken_from_chooses_nothing():
    looks = {
        link.verb: link.filters
        for name in (test_card("Cosmic Cube"), test_card("Planetarium of Wan Shi Tong"))
        for link in card_draw_links(name)
        if link.route == "select"
    }
    assert looks == {"Dig": 0, "Scry": 2}


# invariant: the counter its own fight comes with is on it as it fights
def test_the_counter_that_comes_with_a_fight_keeps_the_fighter_alive():
    # .46 fights a copy at 5 toughness, about one creature of theirs in twenty with 5
    # power or more: .023; without the counter one in eight, .058
    it = test_card("Abomination, Terrifying Titan")
    assert 0.018 < figure(it, "removal", FOUGHT) < 0.032


# invariant: a spell its owner may cast again is not countered
def test_a_spell_its_owner_may_recast_is_sent_back():
    it = test_card("Aven Interrupter")
    assert 0.55 < figure(it, "effect events", "Bounce/spell: yours") < 0.80
    assert figure(it, "counterspells", "measured") == 0
    assert figure(it, "counterspells", "inferred") == 0


# invariant: haste given for good is the arrival's, never a counter
def test_haste_given_for_good_is_no_counter():
    # no figure of the card moves with the rule (a haste counter is unmeasured too):
    # the rule itself is asked of the card's own links
    it = test_card("Rhythm of the Wild")
    haste = [
        link
        for tree in trees_for(it)
        for link in boost_links(tree)
        if bp.HASTE in folded_keywords(link)
    ]
    assert haste
    assert all(bi._for_good(link) is link for link in haste)
    assert figure(it, "boosts", "yours") == 0


# invariant: an "it" after a card put onto the battlefield is that card
@pytest.mark.parametrize(
    ("name", "part"),
    [
        ("Kari Zev, Crew of Two", "yours"),
        ("The Kami War // O-Kagachi Made Manifest", "turned over: yours"),
    ],
)
def test_it_after_another_instruction_is_not_the_card(name, part):
    assert figure(test_card(name), "removal", part) == 0
