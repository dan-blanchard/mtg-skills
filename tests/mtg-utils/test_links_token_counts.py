"""How many tokens a card makes (ADR-0070's amendment of that name): the counted
numbers, an X paid, and a repeating maker's condition, through the public entries on
real cards; the hand values are the work order's (``impact/token-counts/hand.py``)."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest

from mtg_utils._analysis.links import bodies as body_module
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import having, holds, how_many, terms, token_counts
from mtg_utils._analysis.links.bodies import body_links as bodies_of
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    bodies,
    body_worth,
)
from mtg_utils._analysis.links.token_body_impact import token_bodies
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Secure the Wastes", (3.4, 3.8), (2.8, 3.4)),
        ("Avenger of Zendikar", (3.6, 4.0), (1.9, 2.6)),
    ],
)
def test_a_counted_number_is_its_mean_on_the_turn(name, limited, brawl):
    card = test_card(name)
    assert limited[0] < bodies(card, LIMITED) < limited[1]
    assert brawl[0] < bodies(card, BRAWL) < brawl[1]
    # a 1/1, or a 0/1, a token of its own size: 4.5 and 3.5 points a body (6.3 and 5.8
    # by the band)
    assert 3.3 < token_bodies(card, LIMITED).body / bodies(card, LIMITED) < 4.7


def test_two_for_each_x_and_a_token_for_each_opponent():
    plain, twice = test_card("Secure the Wastes"), test_card("Pest Infestation")
    # {X}{X}{G}: half the X, two tokens for each
    assert bodies(twice, LIMITED) == pytest.approx(bodies(plain, LIMITED), rel=0.35)
    adeline = test_card("Adeline, Resplendent Cathar")
    assert bodies(adeline, COMMANDER) > 2 * bodies(adeline, LIMITED)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Xerex Strobe-Knight", 0.10, 0.18),
        # something of yours left on that end step, of the average deck of TMT (.09 .15
        # .21 .26 .30 .31 on turns 3 to 8) over the turns it is out: .749; its own
        # outlet adds to it, which nobody counted
        ("Hidden Stockpile", 0.70, 0.80),
    ],
)
def test_a_repeating_condition_a_file_counts(name, low, high):
    assert low < bodies(test_card(name), LIMITED) < high


def test_an_uncounted_condition_reads_one_firing_in_the_count_too():
    card = test_card("The Book of Exalted Deeds")  # three or more life in a turn
    got = token_bodies(card, LIMITED)
    assert 7.8 < got.body < 8.8
    assert "TK.4" in got.rows
    assert not got.left
    assert bodies(card, LIMITED) == pytest.approx(0.564, abs=0.002)
    angel = token_bodies(test_card("Resplendent Angel"), LIMITED)
    assert 10.2 < angel.body < 11.0  # the curve by size, 2026-12-24


def test_one_use_is_never_more_than_the_repeating_reading():
    card = test_card("Eomer of the Riddermark")
    (link,) = card_body_links(card)
    again = body_worth(card, link, LIMITED, held=False)
    once = replace(link, repeatable=False)
    assert body_worth(card, once, LIMITED, held=False) > again
    assert body_worth(card, link, LIMITED) == again


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # by hand from data/arrival.json: .7 x the share of seen copies cast x the
        # tokens a firing makes ("if you control a creature with power greater than
        # its base power"; "if you gained 5 or more life this turn"; ten tokens)
        ("Baird, Argivian Recruiter", 0.610, 0.527),
        ("Resplendent Angel", 0.586, 0.458),
        ("Georgiou, Terran Emperor", 4.235, 2.976),  # from the code
    ],
)
def test_a_condition_no_file_counts_is_one_firing(name, limited, brawl):
    card = test_card(name)
    assert bodies(card, LIMITED) == pytest.approx(limited, rel=0.01)
    assert bodies(card, BRAWL) == pytest.approx(brawl, rel=0.01)


@pytest.mark.parametrize(
    ("name", "event", "count", "points"),
    [
        # the counted share of your turns with a second draw on each turn it is out,
        # the one it comes on left out: .296 by hand; a second spell .411, and .015 on
        # the opponent's turn after that one
        # a 0/1, a 2/2 and a 1/1 flier, each at its size
        ("Emrakul's Messenger", "second_draw", 0.2958, 1.261),
        ("Jolrael, Mwonvuli Recluse", "second_draw", 0.2958, 2.170),
        (
            "Clarion Spirit",
            "second_spell",
            0.4262,
            2.698,
        ),  # the curve by size, 2026-12-24
    ],
)
def test_the_second_of_an_event_in_a_turn_is_read_at_its_counted_rate(
    name, event, count, points
):
    card = test_card(name)
    (link,) = card_body_links(card)
    assert (link.later_event, link.conditional) == (event, False)
    assert bodies(card, LIMITED) == pytest.approx(count, rel=0.02)
    assert token_bodies(card, LIMITED).body == pytest.approx(points, rel=0.02)


def test_a_card_that_draws_brings_about_its_own_second_draw():
    """The turns with a second draw are counted (event_rates' second_draw): .296 Spawn
    over its later turns, no condition and no one firing."""
    messenger = test_card("Emrakul's Messenger")
    (link,) = card_body_links(messenger)
    assert token_counts.later_event(messenger, link) is not None
    assert token_counts.later_event(test_card("Divination"), link) is None
    once = token_counts.once_if_uncounted(test_card("Divination"), link, LIMITED)
    assert (once.repeatable, once.conditional) == (True, False)
    assert bodies(messenger, LIMITED) == pytest.approx(0.2958, abs=0.003)


def test_the_first_of_an_event_in_a_turn_is_no_condition():
    (link,) = card_body_links(test_card("Psemilla, Meletian Poet"))
    assert (link.later_event, link.conditional) == ("", False)
    assert not token_counts.reads_once({}, [link], LIMITED)


# invariant: neither a maker with no condition nor one whose condition a file counts moves
@pytest.mark.parametrize(
    ("name", "count"), [("Goblin Rabblemaster", 2.2807), ("Crested Sunmare", 0.2928)]
)
def test_what_repeats_freely_or_is_counted_does_not_move(name, count):
    assert bodies(test_card(name), LIMITED) == pytest.approx(count, abs=0.002)


def test_an_instead_reads_the_same_in_the_count_and_in_the_points():
    """An "instead" compares two arms on the same uses: neither is held to one firing
    (Skeletal Swarming's plain Skeletons were, in the points alone: 16.7)."""
    card = test_card("Skeletal Swarming")
    # repinned (wave1-mends): the second Skeleton at .30 of end steps, not .7: 1.774
    # end steps x 1.3 x 4.47 points a Skeleton (the one plain Skeleton 7.93)
    assert token_bodies(card, LIMITED).body == pytest.approx(
        7.30, rel=0.01
    )  # the curve by size, 2026-12-24


def test_a_number_nothing_counts_reads_one():
    """Chasm Skulker's Squids are the counters it has gained by the cards you drew."""
    card = test_card("Chasm Skulker")
    got = token_bodies(card, LIMITED)
    # made as it dies, .440 x 1.12 of copies (a three-drop with a death trigger) x 6.6
    assert 2.07 < got.body < 2.57  # the curve by size, 2026-12-24
    assert "TK.5" in got.rows
    assert not got.left
    assert 0.46 < bodies(card, LIMITED) < 0.52


@pytest.mark.parametrize(
    ("name", "count", "body"),
    [
        # X read as three and two green mana: a five-drop's .350 leaving x 1.221, three
        # Snakes, the later ones worth less: 1.28 x 5.8
        ("Hooded Hydra", 1.31, 5.4),  # from the code  ; the curve by size, 2026-12-24
        # three mana over two X: one and a half, .440 x 1.12 leaving, x 8.3 a flier
        ("Hangarback Walker", 0.739, 4.7),  # the curve by size, 2026-12-24
    ],
)
def test_the_counters_a_card_enters_with_are_the_x_it_is_cast_for(name, count, body):
    card = test_card(name)
    assert bodies(card, LIMITED) == pytest.approx(count, rel=0.02)
    got = token_bodies(card, LIMITED)
    assert got.body == pytest.approx(body, rel=0.05)
    assert "TK.5" not in got.rows


def test_the_cards_own_other_copies_read_as_counted():
    # row R2T.S6.b3: .286 others out as one is cast, counted on FDN
    card = test_card("Hare Apparent")
    (link,) = card_body_links(card)
    assert link.counts == token_counts.OWN_COPIES
    # .871 cast x .286 Rabbits
    assert 0.22 < bodies(card, LIMITED) < 0.28
    assert not token_bodies(card, LIMITED).left


@pytest.mark.parametrize("name", ["Death-Priest of Myrkul", "Kavaron Harrier"])
def test_a_price_nobody_counts_is_the_condition_value(name):
    """The count's own uses, the price at the one condition value (row R2T.G9)."""
    card = test_card(name)
    assert card_body_links(card)[0].price == "mana"
    got = token_bodies(card, LIMITED)
    assert "R2T.G9" in got.rows
    assert got.left == ()


@pytest.mark.parametrize(
    ("name", "count"),
    [("Honden of Life's Web", 1.15), ("Go-Shintai of Shared Purpose", 1.35)],
)
def test_a_permanent_counts_itself_among_what_it_counts(name, count):
    assert bodies(test_card(name), LIMITED) >= count


def test_an_arm_of_a_choice_keeps_its_own_reading():
    card = test_card("Scouring Swarm")
    assert bodies(card, LIMITED) == pytest.approx(1.14, abs=0.01)
    assert bodies(card, COMMANDER) == pytest.approx(1.0345, abs=0.005)
    assert (
        5.84 < token_bodies(card, LIMITED).body < 6.46
    )  # the curve by size, 2026-12-24


# invariant: these two hold on the base of 2026-12-25 too, by design; the card whose own
# Foods are counted since (Of Herbs and Stewed Rabbit) stands in test_links_how_many.py
@pytest.mark.parametrize("name", ["Ocelot Pride", "Ob Nixilis, the Ascended"])
def test_a_supply_of_the_cards_own_is_not_the_average_decks(name):
    card = test_card(name)
    (link,) = card_body_links(card)
    assert token_counts.holds(card, link, LIMITED) is None
    assert token_counts.number_on(card, link, LIMITED) is None


# each end step, so the opponent's turns count too; a turn with life gained in the sets
# that ask (.210 over every set)
def test_each_players_step_adds_both_turns():
    assert bodies(test_card("Crested Sunmare"), LIMITED) == pytest.approx(
        0.2928, abs=0.005
    )


def test_krenko_counts_itself():
    assert bodies(test_card("Krenko, Mob Boss"), LIMITED) > 0.50


def test_a_creature_that_died_is_counted_where_it_was():
    card = test_card("Denethor, Ruling Steward")
    assert bodies(card, LIMITED) == pytest.approx(0.29, abs=0.005)


# invariant: a printed number, with no condition or on a counted event, is not moved
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Hordeling Outburst", 2.288, 1.785),
        ("Bitterblossom", 2.33, 2.27),
        ("Rampaging Baloths", 0.352, 0.349),  # from the code
    ],
)
def test_a_printed_number_is_unmoved(name, limited, brawl):
    card = test_card(name)
    assert bodies(card, LIMITED) == pytest.approx(limited, abs=0.006)
    assert bodies(card, BRAWL) == pytest.approx(brawl, abs=0.006)


def test_three_on_every_turn_is_three_fixed_tokens(monkeypatch):
    card = test_card("Secure the Wastes")
    monkeypatch.setattr(how_many, "x_paid", lambda *_a: ((3, 1.0),))
    three = bodies(card, LIMITED)
    monkeypatch.setattr(how_many, "x_paid", lambda *_a: ((1, 1.0),))
    assert three == pytest.approx(3 * bodies(card, LIMITED), rel=1e-12)


def test_what_the_links_say():
    (made,) = card_body_links(test_card("Secure the Wastes"))
    assert (made.counts, made.count_times) == (how_many.PAID_X, 1)
    asks = {
        "Xerex Strobe-Knight": (f"{holds.EVENT}spells", 2, False),
        "Ob Nixilis, the Ascended": (having.GAINED, 1, False),
        "The Book of Exalted Deeds": None,
    }
    for name, want in asks.items():
        assert [link.asks for link in card_body_links(test_card(name))] == [want]


# invariant: the module holds no figure of its own
def test_the_module_types_in_no_number():
    tree = ast.parse(Path(token_counts.__file__).read_text(encoding="utf-8"))
    numbers = {
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float)
    }
    assert numbers <= {0, 1}


@pytest.mark.parametrize(
    ("name", "kind", "limited", "brawl"),
    [
        # by hand from the discard row of data/event_rates.json on each end step the
        # copy is out (impact/token-count-once/hand2.py): .169 and .138; "if a
        # player discarded" reads the opponent's end step at the same share: .285, .261
        ("Mysterio's Mirage", "discarded", (0.165, 0.173), (0.134, 0.142)),
        ("The Raven Man", "discarded:anyone", (0.278, 0.292), (0.254, 0.268)),
    ],
)
def test_a_counted_discard_is_read_at_its_row(name, kind, limited, brawl):
    card = test_card(name)
    (link,) = card_body_links(card)
    assert (link.gated, link.asks) == (True, (kind, 1, False))
    assert limited[0] < bodies(card, LIMITED) < limited[1]
    assert brawl[0] < bodies(card, BRAWL) < brawl[1]


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # "during your turn", "if it's not their turn": no condition, so the reading
        # is the repeating one at the condition value, as before the slice
        # each at its event's own count on your turn (by hand, join-readers-2/hand2.tsv):
        # an artifact gone (.162 / .152) beside its own use on .2957 of its turns out,
        # less where there is no artifact to give: 1.0 / .95
        ("Oni-Cult Anvil", (0.9, 1.09), (0.86, 1.05)),
        # a turn on which you or an opponent lost life; the creature is cast from .52
        # of its copies (.59 as a plain creature of six mana), and
        # later in the game
        # .2995 before both x .954 (a turn both of you lose life is one) x .757 (her half)
        ("Hela, Mistress of Darkness", (0.209, 0.223), (0.209, 0.223)),
        # an opponent's draw on your turn: nobody counts it, the ladder's .1 a turn
        ("Troi, Winging It", (0.115, 0.12), (0.115, 0.12)),
        # and an attack of a Devil of its own, .53 of the turns: .93 / .92
        ("Zurzoth, Chaos Rider", (0.84, 1.02), (0.79, 1.0)),
        # an opponent's cast on your turn (own_cast_rates' theirs on the other turn)
        ("March of the World Ooze", (0.086, 0.089), (0.087, 0.091)),
    ],
)
def test_a_timing_word_is_no_condition(name, limited, brawl):
    card = test_card(name)
    (link,) = card_body_links(card)
    assert (link.conditional, link.gated, link.on_turns) == (True, False, "other")
    assert token_counts.once_if_uncounted(card, link, LIMITED) == link
    assert limited[0] < bodies(card, LIMITED) < limited[1]
    assert brawl[0] < bodies(card, BRAWL) < brawl[1]


def test_a_second_spell_during_their_turn_is_read_on_each_players_own_turns():
    """The Council of Four: your second spell on your turns, an opponent's on theirs
    (the same share, by symmetry), its own on the turn it comes left out: .233 + .398 =
    .630 and .241 + .357 = .598 by hand."""
    card = test_card("The Council of Four")
    (link,) = card_body_links(card)
    assert (link.gated, link.on_turns, link.later_event) == (
        False,
        "their",
        "second_spell+their_second_spell",
    )
    assert 0.61 < bodies(card, LIMITED) < 0.65
    assert 0.58 < bodies(card, BRAWL) < 0.62
    # any other timing word on such a trigger has no row on its side
    assert token_counts.later_event(card, replace(link, on_turns="other")) is None
    # nor one a further condition gates
    assert token_counts.later_event(card, replace(link, gated=True)) is None


def test_a_later_event_no_file_counts_is_a_condition():
    card = test_card("The Fantasticar")  # your fourth noncreature spell
    (link,) = card_body_links(card)
    assert link.later_event == "noncreature_spells:4"
    assert token_counts.later_event(card, link) is None


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # one firing: .7 x the share of seen copies cast (data/arrival.json), never
        # above the repeating reading (Fathom Fleet Captain, on an attack)
        # repinned (join-left-numbers-3): "if a creature died this turn" counted: 2.27 /
        # 1.93 end steps out x .26 / .28, x .7 for the price nobody counts
        ("Liliana's Devotee", (0.406, 0.415), (0.364, 0.375)),
        ("Death-Priest of Myrkul", (0.372, 0.381), (0.329, 0.338)),
        # .744 / .512 cast x .7 for the life paid x .71 / .76 that you ever gained life
        # by one of her end steps: .5 on each, her own lifelink among it
        ("Tivash, Gloom Summoner", (0.36, 0.38), (0.265, 0.282)),
        ("Fathom Fleet Captain", (0.40, 0.43), (0.38, 0.41)),
        # a Wizard entering x .7 for its {1}: FIN's .083 on limited; on Brawl half of
        # your nontoken creatures that enter, .327 (G800)
        ("Inalla, Archmage Ritualist", (0.057, 0.060), (0.215, 0.24)),
    ],
)
def test_a_price_beside_a_condition_is_one_firing(name, limited, brawl):
    card = test_card(name)
    (link,) = card_body_links(card)
    assert link.gated
    assert link.price
    assert limited[0] < bodies(card, LIMITED) < limited[1]
    assert brawl[0] < bodies(card, BRAWL) < brawl[1]
    # repinned (packet bodies-1): the price at the condition value, in the points too,
    # but for a token of a size nothing counts (Tivash: the life gained)
    got = token_bodies(card, LIMITED)
    assert ("R2T.G9" in got.rows) is not bool(got.left)


def test_the_dearer_maker_reads_no_more_than_the_free_one():
    """Compy Swarm has the Devotee's condition, nothing to pay and the same cost."""
    free, paid = test_card("Compy Swarm"), test_card("Liliana's Devotee")
    assert bodies(paid, LIMITED) <= bodies(free, LIMITED)


def test_a_price_alone_keeps_its_repeating_reading():
    card = test_card("Kavaron Harrier")
    (link,) = card_body_links(card)
    assert (link.price != "", link.gated) == (True, False)
    assert token_counts.once_if_uncounted(card, link, LIMITED) == link


def test_an_if_you_do_beside_a_timing_word_is_a_condition(monkeypatch):
    """Machinery: a timing word excuses no "if you do" that is no price."""
    card = test_card("Hela, Mistress of Darkness")
    monkeypatch.setattr(terms, "after_is_condition", lambda _site, **_kw: True)
    (link,) = (lk for tree in trees_for(dict(card)) for lk in bodies_of(tree))
    assert link.gated


def test_a_condition_with_no_reason_found_is_no_timing_word(monkeypatch):
    """Machinery: a link is excused only where a timing word or a price is found."""
    card = test_card("Griffin Aerie")
    (tree,) = trees_for(dict(card))
    (link,) = bodies_of(tree)
    monkeypatch.setattr(terms, "open_conditions", lambda _site: ())
    monkeypatch.setattr(body_module.boosts, "_conditions", lambda *_: ())
    monkeypatch.setattr(terms, "after_is_condition", lambda _site, **_kw: False)
    unit = next(u for u in tree.units if body_module.token_makers(tree, u))
    (node,) = body_module.token_makers(tree, unit)
    assert link.gated
    assert body_module._timing_words(tree, unit, node, "") == (True, "")


@pytest.mark.parametrize(
    ("name", "counts", "low", "high"),
    [
        # by hand 1.90: cast on .632 of its copies (its own count), 1.87 creatures of
        # yours at the end of turn 4, 2.32, 2.66, 2.91, 3.10, 3.25 after it
        ("Moogles' Valor", "creatures", 1.75, 2.05),
        # by hand 1.07 to 1.19: cast on .455, 2.15 to 2.9 nontoken creatures
        ("Multiversal Incursion", "yours:Creature & NonToken", 1.0, 1.25),
    ],
)
def test_one_for_each_of_a_group_is_as_many_as_the_group(name, counts, low, high):
    card = test_card(name)
    (link,) = card_body_links(card)
    assert (link.count, link.counts, link.count_times) == (None, counts, 1)
    assert low < bodies(card, LIMITED) < high


# invariant: its card was Valduk, whose count is now read
def test_a_group_nobody_counts_is_read_as_one_and_says_so():
    """The graveyard's creature cards and your creature tokens are counted; the muster
    counters on one enchantment are not."""
    grist = test_card("Grist, Voracious Larva")
    assert having.BURIED in {link.counts for link in card_body_links(grist)}
    rhys = test_card("Rhys the Redeemed")
    assert "yours:Creature & Token" in {ln.counts for ln in card_body_links(rhys)}
    legion = test_card("Assemble the Legion")
    (link,) = card_body_links(legion)
    assert token_counts.number_unread(legion, link, LIMITED)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # {3}{G/P} turns it on about half its casts: one as it turns, one as it dies
        ("Blightreaper Thallid", 0.5, 0.8),
        # a Siege that falls on half its casts, then about one use of two tokens
        ("Invasion of Mercadia", 0.4, 0.8),
        # six mana to turn, then a hit on a player
        ("Shrill Howler", 0.05, 0.2),
        # a spell prepared once, cast on two thirds of its creature's casts
        ("Strife Scholar", 0.7, 1.2),
        # prepared as it comes, and again for each creature card in the graveyard
        ("Lluwen, Exchange Student", 1.1, 1.8),
        # six artifacts to craft it
        ("Tetzin, Gnome Champion", 0.2, 0.9),
    ],
)
def test_a_back_makes_its_tokens_on_the_turns_it_is_the_back(name, low, high):
    """The count the tuner reads (``impact.bodies``) and the card's own sheet are one:
    a back's makers read as if they were always there made 1.1 to 2.8."""
    card = test_card(name)
    got = bodies(card, LIMITED)
    assert low < got < high
    tokens = next(f for f in fm.FAMILIES if f.label == "tokens")
    sheet = fm.read_by_face(tokens, card, LIMITED, None)
    assert got == pytest.approx(sum(f.value or 0 for f in sheet), abs=0.001)


# invariant: one of a number nobody counts makes its two, as before the number was read
def test_one_of_an_uncounted_number_makes_all_its_tokens():
    """ "For each opponent who controlled a creature returned this way, you create two
    1/1 Faeries": six mana, cast on two thirds of the copies, one opponent's two."""
    assert 1.1 < bodies(test_card("Faerie Slumber Party"), LIMITED) < 1.5
