"""What a line of the most-played cards does, where the judges of 2026-12-26 found it
misread (ADR-0070's amendment "whom a line takes, how many and how large"): real cards
through the registry's entry on limited, each beside the figure worked by hand from named
inputs."""

import hashlib
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.job_quality import job_score, removal
from mtg_utils._analysis.links import (
    ability_classes,
    cost_impact,
    learned,
    life_impact,
    turn_events,
)
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.boosts import boost_links
from mtg_utils._analysis.links.graveyard_impact import graveyard_cards_moved
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils._analysis.signals import extract_signals
from mtg_utils._card_ir.trees import trees_for

#: Limited with each card's own logged uses, as the tuner and the page read it.
LIMITED = im.BOARDS["limited"]


def figures(name: str, family: str, board: im.Board = LIMITED) -> dict:
    """A family's figures as the page shows them, by part."""
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    return {
        one.part: one for x in read.families if x.family == family for one in x.figures
    }


def value(name: str, family: str, part: str, board: im.Board = LIMITED) -> float:
    one = figures(name, family, board).get(part)
    return one.value if one else 0.0


TOKENS = "creature tokens' bodies"
ATTACK = "arrival attack (one opponent)"
OTHER_FACE = "turned over: theirs"
COUNTS_SHA256 = "918d6174f2639d8f3f5ecbf0647cef810b81289e53fb47c18a6148eac986f51e"


@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # .88 casts x .613 sneaked x (3 power less the 1.38 given back)
        ("Oroku Saki, Shredder Rising", 0.88),
        # .785 casts x .656 sneaked x (5 less 1.38)
        ("Foot Ninjas", 1.87),
        # a 1/3 sneaked in for {B} takes less than the attacker given back would have:
        # .95 casts x .226 x (1 less 1.38)
        ("Splinter, Hamato Yoshi", -0.08),
        # 1/3, +1/+0 for each other creature: 1.45 to 2.16 others stood there in the log:
        # .9 casts x .443 x (1 + 1.6 less 1.38)
        ("Leonardo, Big Brother", 0.47),
        # 2/3, "attacking creatures you control have double strike", himself one of them:
        # .83 casts x .428 x (2 x 2 less 1.38)
        ("Raphael, the Nightwatcher", 0.93),
        # double strike of his own; his two costs are equal, so the kind's .468: .855
        # casts x .468 x (2 x 3 less 1.38). Struck once it would be .65
        ("Leonardo, Sewer Samurai", 1.85),
    ],
)
def test_a_creature_sneaked_in_attacks_for_the_one_given_back(name, by_hand):
    """CR 702.190a and b, 508.4d: attacking and unblocked, in the place of an unblocked
    attacker returned to its owner's hand, whose printed power was counted: 1.38."""
    assert value(name, "creature body", ATTACK) == pytest.approx(by_hand, abs=0.05)


# invariant: kills the mutation that takes the block off every cast
def test_a_sneaked_creature_misses_its_first_block():
    """It enters tapped (CR 702.190b, 509.1a): on the counted share of its casts, what
    row B5.2 takes off a creature that always does."""
    card = testkit.test_card("Foot Ninjas")
    got = bp.presence(card, LIMITED)
    assert bp.sneaked(card) == pytest.approx(0.656, abs=0.001)
    # half a round of a 5/5, about 7.1 points (8.5 on turn 5, 7.3 on turn 8, less where
    # it is held back), x .605 cast x .656 sneaked; lost on every cast it would be 2.1
    by_hand = -0.5 * 7.1 * 0.605 * 0.656
    assert got.sources[bp.UNTAPS_NEXT] == pytest.approx(by_hand, abs=0.15)
    # and by the registry, at its own .785 casts: 12.8 whole less 1.85
    assert value("Foot Ninjas", "creature body", "yours") == pytest.approx(
        11.0, abs=0.4
    )
    # a card with no sneak cost loses nothing
    plain = testkit.test_card("Grizzly Bears")
    assert bp.sneaked(plain) == 0
    assert bp.sneaked_attack(plain, LIMITED) is None


def test_a_sneak_card_nobody_could_count_reads_its_kinds_share():
    """Her two costs are equal, so no count can tell them apart: the kind's .468."""
    card = testkit.test_card("Dark Leo & Shredder")
    kind = cost_impact.cheaper_casts_input()["keyword"]["Sneak"]["share"]
    assert bp.sneaked(card) == kind


def test_a_token_that_enters_attacking_attacks():
    """Pugnacious Pugilist's Devil (CR 508.4): .81 made a copy (its own count) x 1 power
    x the .76 of 1/1 attackers not blocked as they come; tapped, it misses a block."""
    got = value("Pugnacious Pugilist", TOKENS, ATTACK)
    assert got == pytest.approx(0.81 * 0.76, abs=0.04)
    # a Goblin gone as the turn ends has that attack for its one round
    assert ATTACK not in figures("Shock Brigade", TOKENS)


def test_the_three_counts_are_the_pinned_file():
    file = Path(turn_events.__file__).parents[2] / "data" / "sneak_and_off_turn.json"
    assert hashlib.sha256(file.read_bytes()).hexdigest() == COUNTS_SHA256


def test_the_attacker_given_back_is_a_small_one():
    """58,454 sneaks: 11% had power 0, half 1, a third 2: .50 + .64 + .14 + .05 + ..."""
    rows = turn_events._data(turn_events._LINES)["given_back"]
    by_hand = sum(int(k) * v for k, v in rows["share_by_power"].items())
    assert turn_events.given_back() == pytest.approx(by_hand, abs=0.001)
    assert 1.3 < turn_events.given_back() < 1.45 < turn_events.attacker_power(5)


def test_the_mean_attacker_is_the_files():
    """Turn 5: 1.9054 power from .8972 attackers."""
    assert turn_events.attacker_power(5) == pytest.approx(1.9054 / 0.8972, abs=0.001)


@pytest.mark.parametrize(
    "name",
    [
        "Battle-Scarred Goblin",  # "it deals 1 damage to each creature blocking it"
        "Goblin Javelineer",  # "... to target creature blocking it"
        "Wall of Nets",  # "exile all creatures blocked by this creature"
    ],
)
def test_what_stands_in_a_block_with_your_creature_is_not_yours(name):
    """You attack with your creatures and they block with theirs (CR 508.1a, 509.1a):
    nothing of yours is taken, nor could be aimed at."""
    got = figures(name, "removal")
    assert got["theirs"].value > 0
    assert not [part for part in got if part.startswith("yours") and got[part].value]


INSTEAD = "theirs: {}, alternative to its creature"


def test_an_aura_on_any_nonland_permanent_ends_an_artifact_too():
    """Minimus Containment, "Enchant nonland permanent": Buy Your Silence's kinds at two
    mana less, so a little more of each (.18 and .15 there); no land, which neither
    names."""
    got = figures("Minimus Containment", "removal")
    paid_more = figures("Buy Your Silence", "removal")
    for kind in ("artifact", "enchantment"):
        part = INSTEAD.format(kind)
        assert 1 < got[part].value / paid_more[part].value < 1.6
        assert 0.18 < got[part].value < 0.3
    assert not [part for part in got if "land" in part]


def test_a_historic_permanent_may_be_an_artifact_or_a_saga():
    """Lost to Legend (CR 700.6): .67 casts x the .16 of boards with an artifact that is
    no creature as it is cast; a Saga is one board in a hundred."""
    got = figures("Lost to Legend", "removal")
    assert got[INSTEAD.format("artifact")].value == pytest.approx(0.107, abs=0.02)
    assert 0 < got[INSTEAD.format("enchantment")].value < 0.02


@pytest.mark.parametrize(
    ("name", "part", "by_hand"),
    [
        # .88 arrivals x the .93 of its own logged takes that were a creature
        ("Momentum Breaker", "theirs", 0.82),
        # the turned back's deaths, .22 a copy, x the .79 counted so
        ("Pyretic Prankster // Glistening Goremonger", "turned over: theirs", 0.174),
    ],
)
def test_a_victim_gives_a_creature_where_they_have_not_the_other(name, part, by_hand):
    """A creature or Vehicle of their choice: a creature as often as the card's own
    games tell; a quarter is "any permanent"."""
    assert value(name, "removal", part) == pytest.approx(by_hand, abs=0.01)


def test_any_number_of_players_graveyards_go_whole():
    """Thraben Charm, "Exile any number of target players' graveyards": each card there
    on that turn, as Rakdos Charm's "Exile target player's graveyard" at the same cost,
    and each opponent's."""
    whole = im.BOARDS["commander"]
    charm, other = testkit.test_card("Thraben Charm"), testkit.test_card("Rakdos Charm")
    assert graveyard_cards_moved(charm, LIMITED).theirs == pytest.approx(2.24, abs=0.05)
    assert graveyard_cards_moved(charm, whole).theirs == pytest.approx(
        whole.opponents * graveyard_cards_moved(other, whole).theirs
    )


@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # 1.00 a copy (its own count) x .96 x .915, as Rabid Bite a cast
        ("Hunter's Talent", 0.878),
        # .656 paid a copy (its own count: it is a Dinosaur itself) x .96 x .915, though
        # the Dinosaur that deals the damage is chosen, never Itzquinth's own two
        ("Itzquinth, Firstborn of Gishath", 0.576),
        # .756 casts x .915 x (1 - .143^.40), power 5 over power 4 on the curve
        ("Selesnya Charm", 0.374),
    ],
)
def test_a_kill_is_no_surer_than_its_size(name, by_hand):
    assert value(name, "removal", "theirs") == pytest.approx(by_hand, abs=0.02)


def test_a_bite_by_a_creature_chosen_is_no_small_kill():
    """ "Target Dinosaur you control deals damage equal to its power": any size, so the
    interaction job reads no two damage."""
    card = testkit.test_card("Itzquinth, Firstborn of Gishath")
    assert not removal.features(card).get("small")
    assert job_score(card, "interaction") == pytest.approx(0.42, abs=0.03)


def test_a_token_reads_its_own_words_as_a_card_does():
    """This token can't block or be blocked by non-Spirit creatures: Spirits alone
    block it, the counted "except by one kind", and it blocks next to nothing."""
    (link,) = card_token_body_links(testkit.test_card("Foggy Swamp Spirit Keeper"))
    assert [one.kind for one in link.body.evasions] == ["quality"]
    assert link.body.cant_block
    # a plain 1/1 there is worth 2.02 on turn 8: + .53 evasion, - 1.03 for no block
    rents = bp.rents_on(link.body, LIMITED, 8, token=True)
    assert sum(points for *_, points in rents) == pytest.approx(1.52, abs=0.05)


def test_a_tokens_line_that_is_learned_on_a_card_is_learned_on_it():
    """The Tiger God "can't be blocked by more than one creature": .45 made a copy, about
    two and a quarter turns out each."""
    (one,) = learned.learned_lines(testkit.test_card("White Tiger, Ava Ayala"), LIMITED)
    assert one.kind == "static:CantBeBlockedByMoreThan"
    assert 0.8 < one.amount < 1.3


def test_prowess_printed_twice_triggers_twice():
    """Gitaxian Spellstalker, CR 702.108b: +2/+2 a noncreature spell, about twice the
    front's one."""
    (back,) = [
        link
        for tree in trees_for(testkit.test_card("Khenra Spellspear"))
        for link in boost_links(tree)
        if link.verb == "Prowess" and "Spellstalker" in link.card
    ]
    assert (back.power, back.toughness) == (2, 2)


def test_the_rows_of_a_die_are_shares_of_one_roll():
    """Scion of Stygia, "1-9 | Tap that creature. 10-20 | Tap that creature. It doesn't
    untap ...": .87 arrivals tap one creature each, .45 and .55 of them by row."""
    lines = learned.learned_lines(testkit.test_card("Scion of Stygia"), LIMITED)
    tapped = value("Scion of Stygia", "taps", "theirs: tapped")
    assert sum(one.amount for one in lines) == pytest.approx(tapped, abs=0.001)


@pytest.mark.parametrize(
    ("name", "logged", "yours"),
    [
        # .546 casts x 2.68 creatures a cast in the log; the Gates you control: about one
        # on turns 5 to 7 (``kinds_of_land.json``: .93 and 1.26), so .25 to .34 of the
        # .94 of yours a sweep of any size takes
        ("Gates Ablaze", 1.46, 0.32),
        # the permanent cards in your graveyard as it comes, two to three: .54 to .80 of
        # the .89 of yours
        ("Terror Tide", 1.61, 0.64),
    ],
)
def test_the_count_sizes_what_a_sweep_takes_of_yours_alone(name, logged, yours):
    """Its caster picks the moment (CR 608.2h), so theirs stays a sweep's of any size at
    the card's own casts, a sixth to a quarter below its logged kills, and says LOW."""
    got = figures(name, "removal")
    assert 0.72 * logged < got["theirs"].value < logged
    assert im.WAITED_FOR in got["theirs"].words
    assert got["yours"].value == pytest.approx(yours, abs=0.06)
    assert im.WAITED_FOR not in got["yours"].words


def test_a_sweep_that_counts_what_no_file_holds_is_not_said_to_wait():
    """Mutilate counts your Swamps by the lands you have, on both sides."""
    assert im.WAITED_FOR not in figures("Mutilate", "removal")["theirs"].words


def test_an_ability_copied_is_no_spell_copied():
    """Echo, "Copy target activated or triggered ability" (CR 707.10): its own learned
    kind, never the copied spell's."""
    lines = learned.learned_lines(
        testkit.test_card("Echo, Perceptive Prodigy"), LIMITED
    )
    assert {one.kind for one in lines} == {"CopySpell/ability"}


@pytest.mark.parametrize(
    ("name", "theirs", "yours"),
    [
        # .1896 hits a copy; 5,486 on the opponent and 3,069 on its holder: 4 life x .95
        ("Scytheclaw Raptor", 0.46, -0.26),
        # .2016 hits a copy; 2,194 and 1,677
        ("Adrenaline Jockey", 0.434, -0.33),
    ],
)
def test_each_player_who_casts_off_turn_is_hit_by_the_counted_share(
    name, theirs, yours
):
    """The log's hits a copy hold both players' spells; whose turn each fell on is
    counted (``sneak_and_off_turn.json``), and each half reads its share."""
    assert value(name, "life", "theirs") == pytest.approx(theirs, abs=0.02)
    assert value(name, "life", "yours") == pytest.approx(yours, abs=0.02)


@pytest.mark.parametrize("board", [im.LIMITED, im.BOARDS["brawl"]])
def test_your_own_off_turn_spells_nobody_counted_are_said(board):
    """The opponents' half alone, and the word that yours is left out: never a zero
    answer, which would say it was looked at and is nothing."""
    read = vr.card_readout(testkit.test_card("Scytheclaw Raptor"), board)
    (life,) = [one for one in read.families if one.family == "life"]
    assert {one.part for one in life.figures if one.value} == {"theirs"}
    assert life_impact.YOURS_TO_HOLD in life.left
    assert life_impact.YOURS_TO_HOLD not in ability_classes.ZERO_ANSWERS


def test_a_warped_cards_static_stands_its_one_turn():
    """Drix Fatemaker (CR 702.185a): its counter trigger is logged 1.44 times a copy, the
    warped arrivals among them, so the first figure holds every counter; the second cast
    has the trample alone, which is gone that turn: next to nothing, not a whole stay."""
    placed = value("Drix Fatemaker", "boosts", "counters placed")
    assert 1.25 < placed < 1.443
    got = figures("Drix Fatemaker", "second cast")
    (warped,) = [f for p, f in got.items() if p.endswith("boosts: yours")]
    assert 0 < warped.value < 0.2


def test_your_side_of_an_or_keeps_what_it_asks():
    """Bumi Bash, "Destroy target land creature or nonbasic land": a creature of yours
    is as seldom a land as one of theirs is, one board in fifty."""
    card = testkit.test_card("Bumi Bash")
    (destroy,) = [k for k in im.counted_links(card) if k.verb == "Destroy"]
    for side in ("theirs", "yours"):
        assert 0 < im.card_link_impact(card, destroy, LIMITED, side) < 0.03


# invariant: kills the mutation that counts exiled tokens as cards
def test_a_card_exiled_until_a_creature_leaves_is_lost_for_that_long():
    """Deep-Cavern Bat (CR 610.3): .86 cards a copy x the .56 of the rounds left that a
    creature of two mana keeps a card away (``exile_until.json``, its tokens out)."""
    lost = value("Deep-Cavern Bat", "card draw", "theirs: cards lost")
    # its tokens counted as cards it would be .52
    assert lost == pytest.approx(0.86 * 0.56, abs=0.02)


def test_the_role_a_creature_returns_with_is_said():
    """Not Dead After All: the Wicked Role's +1/+1 is in the returned creature's size,
    so an arrival is worth more than Fake Your Own Death's, which brings none."""
    worth = {}
    for name in ("Not Dead After All", "Fake Your Own Death"):
        got = figures(name, "arrivals")
        body = got["yours, the arrivals' presence"]
        worth[name] = body.value / got["yours creature"].value
        said = any("Role" in word for word in body.words)
        assert said == (name == "Not Dead After All")
    assert worth["Not Dead After All"] > worth["Fake Your Own Death"] + 1


def test_a_creature_that_comes_back_with_a_counter_has_it():
    """Parting Gust, no gift promised: the .14 creatures of yours that re-enter have a
    +1/+1 counter each, about two points apiece."""
    back = value("Parting Gust", "removal", "yours, if aimed at your own: re-entered")
    got = figures("Parting Gust", "boosts")
    assert got["counters placed"].value == pytest.approx(back, abs=0.02)
    assert 0.18 < got["yours"].value < 0.35
    # as its creature is, a figure for an aim at your own; a pump for anyone is not
    assert "if aimed at your own" in " ".join(got["yours"].words)
    pump = figures("Travel Preparations", "boosts")["yours"]
    assert pump.value > 0
    assert "if aimed at your own" not in " ".join(pump.words)


def test_a_kicked_line_takes_as_many_as_there_are():
    """The Eagles Are Coming!: .66 casts, .39 of them kicked (4,839 logged; .29 before
    they were counted): .40 plain ones make one Bird, .26 a Bird for each of the three
    creatures you have by turns 7 to 10."""
    birds = value("The Eagles Are Coming!", "tokens", "yours")
    assert birds == pytest.approx(0.40 + 0.26 * 3, abs=0.08)
    assert value("The Eagles Are Coming!", "removal", "yours") > 0.42


def test_x_copies_of_each_of_x_targets_are_x_times_x():
    """Doppelgang on turn 8, 9 or more mana in half its casts: X = 2 makes four."""
    (made,) = card_token_body_links(testkit.test_card("Doppelgang"))
    assert made.each_of_x
    assert 10 < value("Doppelgang", TOKENS, "yours") < 14
    # four bodies at once, each priced as if it came alone
    said = figures("Doppelgang", TOKENS)["yours"].words
    assert any(word.startswith("HIGH: each copy") for word in said)


def test_up_to_three_targets_counted_in_full_say_so():
    """Daring Discovery, "Up to three target creatures can't block this turn": .727
    casts x 3, HIGH; Shock Brigade names no number of targets."""
    (got,) = figures("Daring Discovery", "effect events").values()
    assert got.value == pytest.approx(0.727 * 3, abs=0.1)
    assert any("each target its words allow" in word for word in got.words)


def test_a_token_a_token_makes_is_said_to_be_unread():
    """Reef Worm: a 3/3 Fish where it dies (.50 a copy), whose own death makes the 6/6
    nobody reads."""
    body = figures("Reef Worm", TOKENS)["yours"]
    assert 4 < body.value < 6
    assert any("a token's own ability makes" in word for word in body.words)


def test_the_token_a_woken_lands_attack_makes_reads_its_own_count():
    """Den of the Bugbear: the 3/2 it becomes .645 times a copy, half a round each at
    .95 of about 4.4 points, 1.35; and .64 Goblins that stand at the end of each such
    turn, .415 a copy, a 1/1 token worth 5.9 on turn 6 to 4.0 on turn 10, about 4.6."""
    whole = value("Den of the Bugbear", "bodies made (no token)", "yours")
    assert turn_events.woken_attack() * 0.645 == pytest.approx(0.43, abs=0.03)
    assert whole == pytest.approx(0.5 * 0.95 * 0.645 * 4.4 + 0.415 * 4.6, abs=0.2)


# invariant: kills the mutation that leaves a victim's artifact tokens out
def test_a_victim_with_an_artifact_token_may_give_that():
    """Glistening Goremonger, "each opponent sacrifices an artifact or creature", on a
    board that reads no card's own takes: .153 of its back's deaths a copy; an opponent
    has an artifact in .24 of boards or a token of one in .13, so a creature goes in .66
    of them. With the tokens left out it would be .115."""
    name = "Pyretic Prankster // Glistening Goremonger"
    got = value(name, "removal", OTHER_FACE, im.LIMITED)
    assert got == pytest.approx(0.153 * 0.66, abs=0.007)


# invariant: kills the mutation that drops CombatRelation from the read
@pytest.mark.parametrize("name", ["Greater Werewolf", "Dread Wight"])
def test_a_counter_on_what_blocks_it_is_on_their_creature(name):
    """ "Each creature blocking or blocked by this creature" is another player's (CR
    509.1a), so the counter put on it is none of yours."""
    scopes = {(one.key, one.scope) for one in extract_signals(testkit.test_card(name))}
    assert ("opponent_counter_grant", "opponents") in scopes
