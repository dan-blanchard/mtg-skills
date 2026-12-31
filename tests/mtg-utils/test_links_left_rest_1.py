"""The most played cards that were still read wrong, the second list (left-rest-1): each
test a real card, the figure worked by hand beside it."""

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import effect_events_impact as events_impact
from mtg_utils._analysis.links import errs, prices
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import BOARDS

LIMITED, BRAWL = BOARDS["limited"], BOARDS["brawl"]
_HASTY = "f0d3219436a57428e031821c41b95b49364327a2e81cb5f10379d2148d77cdf7"
_KICKED = "5f9c79cf1af65c17b10f7d72d41ce2d78b7b70cb83653ff965c0dfb265f7f49b"
_LAND_LIFE = "055896ca401c7e1bffd24137fe7f0749c1cad9e013186cf7ad0ea18778e929d3"


def _figures(name: str, board=LIMITED) -> dict:
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    return {
        (one.family, f.part, f.unit): f for one in read.families for f in one.figures
    }


def _of(name: str, family: str, part: str = "yours", board=LIMITED):
    (got,) = [
        f
        for (fam, p, _u), f in _figures(name, board).items()
        if (fam, p) == (family, part)
    ]
    return got


def test_the_counted_file_is_the_scripts():
    data = files("mtg_utils").joinpath("data/land_life.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == _LAND_LIFE
    paid = json.loads(data)["paid"]
    assert (paid["3"]["plays"], paid["2"]["plays"]) == (130913, 32599)


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # 3 life on .325 of the plays of such lands: .98
        ("Sink into Stupor // Soporific Springs", 0.85, 1.1),
        # 2 life on .215 of them: .43
        ("Steam Vents", 0.36, 0.5),
    ],
)
def test_a_lands_life_is_paid_as_often_as_counted(name, least, most):
    assert -most < _of(name, "life").value < -least
    # nobody counted them there: paid where the mana has a use (the stated rule)
    assert _of(name, "life", board=BRAWL).value < -most


def test_a_kind_of_several_names_reaches_the_cards_own_tokens():
    """At Knifepoint: outlaws (five kinds) have first strike on your turn, and its own
    Mercenaries are outlaws: 1.1 points on the average deck's, .3 to .5 on its own."""
    assert 1.3 < _of("At Knifepoint", "boosts").value < 1.7


def test_a_token_held_to_one_kind_of_blocker_says_so():
    """Foggy Swamp Spirit Keeper's Spirits can't block or be blocked by non-Spirits."""
    said = _of("Foggy Swamp Spirit Keeper", "creature tokens' bodies").words
    assert any(w.startswith("LOW") and "of one kind alone" in w for w in said)


def test_a_second_cast_paid_by_taps_costs_their_block():
    """Group Project's flashback taps three creatures: a sorcery is cast after combat, so
    each loses its block of that round, at the .57 second casts a copy was logged with:
    .57 x 3 x half of a cheap body's rent of a round (about 2.1) = 1.8 points."""
    paid = _of("Group Project", "prices", "yours: creatures tapped as a price")
    assert -2.1 < paid.value < -1.5
    assert paid.words == (prices.AFTER_COMBAT,)


def test_the_counted_kicks_are_the_scripts():
    data = files("mtg_utils").joinpath("data/kicked_spells.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == _KICKED
    assert len(json.loads(data)["cards"]) == 25


def test_a_kicked_spell_is_kicked_as_often_as_counted():
    """Fires of Victory draws a card if kicked: .52 of its .86 casts a copy, .45 cards,
    where its lands and its blue pay for .19. Tolarian Geyser gains 3 life if kicked:
    .44 of its .87 casts, 1.1 points."""
    drawn, gained = _of("Fires of Victory", "card draw"), _of("Tolarian Geyser", "life")
    assert 0.38 < drawn.value < 0.52
    assert 0.95 < gained.value < 1.3
    assert not any("702.33a" in word for one in (drawn, gained) for word in one.words)


def test_half_of_a_players_creatures_is_half_of_each_count():
    """Rush of Dread: an opponent with one creature or more sacrifices half of them,
    rounded up: one of one or two, two of three or four, 1.4 to 1.5 over the counts of
    limited, for each of its .73 casts."""
    assert 0.95 < _of("Rush of Dread", "removal", "theirs").value < 1.2


def test_the_counted_hasty_tokens_are_the_scripts():
    data = files("mtg_utils").joinpath("data/hasty_tokens.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == _HASTY
    held = json.loads(data)
    assert held["any"]["casts"] == sum(one["casts"] for one in held["cards"].values())


def test_a_counter_on_the_next_creature_cast_waits_for_one():
    """Summon: Fenrir's second chapter: .80 of the copies get to it, and a creature of
    yours comes on .58 to .60 of such turns: .47 counters. The line's own log, 1.24 a
    copy, holds the chapter and the trigger it sets up alike and is not read for it."""
    placed = _of("Summon: Fenrir", "boosts", "counters placed")
    assert 0.38 < placed.value < 0.56
    # Yuna's is an ability you activate: on the turn you have a creature to cast
    assert _of("Yuna, Grand Summoner", "boosts", "counters placed").value > 0.8


def test_a_dies_rows_come_at_the_faces_they_cover():
    """Lightfoot Rogue attacks and rolls: +0/+0 on nine faces of twenty, +1/+0 on ten,
    +3/+0 and first strike on one, each with deathtouch. One of the three a roll: .32
    points, .46 and .94 at .45, .5 and .05 of them: .42; the three joined read 1.04."""
    assert 0.36 < _of("Lightfoot Rogue", "boosts").value < 0.49


def test_the_first_arm_of_an_instead_keeps_the_uses_the_second_leaves():
    """Elder Cathar's death gives a counter on .45 to .53 of the copies, two where it goes
    on a Human, .37 of them: .62 to .73 counters. The points read the first arm alone,
    .70: the two are .45 x .63 of one counter and .45 x .37 of two."""
    placed = _of("Elder Cathar", "boosts", "counters placed").value
    points = _of("Elder Cathar", "boosts").value
    assert 0.55 < placed < 0.75
    assert 0.85 < points < 1.1


def test_a_life_above_its_start_is_counted():
    """Elenda, Saint of Dusk: +1/+1 and menace on .35 of her own turns out, +5/+5 on
    .07 (counted 2026-12-31; the average deck's .08 to .09 before), no .7 of them. The
    average deck's share, and the word that it is LOW, stay where nobody counted."""
    grown = _of("Elenda, Saint of Dusk", "boosts")
    assert 0.85 < grown.value < 1.2
    assert not any(errs.A_LIFE_OF_ITS_OWN.row in word for word in grown.words)
    brawl = _of("Elenda, Saint of Dusk", "boosts", board=BRAWL)
    assert brawl.value > 0.6
    assert any(errs.A_LIFE_OF_ITS_OWN.row in word for word in brawl.words)


# invariant: the edict took a stated share before, a measured one now, near each other
def test_an_edict_that_spares_its_host_takes_a_second_creature():
    """Sporogenic Infection, .81 casts a copy: "a creature other than enchanted
    creature" is sacrificed where they have a second one, .5 to .65 of the time, and the
    enchanted one is dealt damage in half the games of the .74: .4 to .53 and .37."""
    assert 0.75 < _of("Sporogenic Infection", "removal", "theirs").value < 0.92


def test_all_but_the_enchanted_creature_is_their_whole_side():
    """Secret Invasion exiles "target creature other than enchanted creature": every
    creature of theirs, .49 of a copy."""
    assert 0.42 < _of("Secret Invasion", "removal", "theirs").value < 0.55


def test_a_hidden_card_waits_for_what_plays_it():
    """Rabble Rousing plays the card it set aside once you control ten creatures: the
    average deck has so many on .00 to .03 of its turns, its own tokens uncounted."""
    hidden = _of("Rabble Rousing", "card draw")
    assert 0 < hidden.value < 0.05
    assert any(errs.A_CARD_SET_ASIDE.row in word for word in hidden.words)


def test_a_creature_is_suspected_by_the_uses_no_earlier_one_made():
    """Repeat Offender: .59 uses a copy, .175 of them on a creature an earlier one has
    suspected, which place the counter: .42 suspect it."""
    uses = _of("Repeat Offender", "effect events", "Suspect: yours")
    placed = _of("Repeat Offender", "boosts", "counters placed")
    assert 0.36 < uses.value < 0.47
    assert uses.value + placed.value == pytest.approx(0.59, abs=0.02)


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .59 counters a copy: four on .00 to .05 of its turns, .03 of 1.95 points, and
        # .96 for the counters themselves; at .7 of the turns it read 2.27
        ("Vadmir, New Blood", 0.85, 1.15),
        # 1.84 counters: three on .19 to .42 of turns 5 to 9, .7 of 2.05 points and 3.3
        # for the counters; at .7 of the turns it read 5.0
        ("Warden of the Inner Sky", 3.7, 4.4),
    ],
)
def test_so_many_counters_of_its_own_are_counted(name, least, most):
    assert least < _of(name, "boosts").value < most


def test_a_death_trigger_the_card_gives_itself_waits_for_its_death():
    """Oculus Whelp: "this creature has 'When this creature dies, draw a card'": it dies
    on .56 of the .73 casts at the most, and its condition stands at the one value, .7:
    .29 cards at the most; read as often as it was cast, .48."""
    assert 0.2 < _of("Oculus Whelp", "card draw").value < 0.32


def test_a_death_the_card_gives_itself_is_not_the_casts_count():
    """Thief of Existence gains "when this creature leaves the battlefield, target
    opponent draws a card" as it is cast: .75 to .95 casts, of which .53 leave: .4 to
    .5 cards at the most, and .7 of that for what it asks; the cast's count is .71."""
    given = _of("Thief of Existence", "card draw", "theirs: cards gained")
    assert 0.25 < given.value < 0.5


def test_a_chapters_own_trigger_is_not_the_chapters_count():
    """The line's log holds the chapter and the trigger it sets up alike. Thunder of
    Unity II and III: .64 to .8 of the copies get there, .75 to 1 creatures of yours
    come on such a turn: 1.0 to 1.6 life; 3.4 by the log. The Last Ronin III: three
    counters on .64 of the copies, one creature attacking alone on under half of them."""
    assert 0.9 < _of("Thunder of Unity", "life", "theirs").value < 1.7
    assert 0.6 < _of("The Last Ronin", "boosts", "counters placed").value < 1.2


def test_what_another_player_turns_down_is_asked_once():
    """Braids's Frightful Return: its third chapter comes .64 times a copy, and .7 of
    the opponents give up nothing: 2 life of each, .85; asked twice it was .59."""
    assert 0.75 < _of("Braids's Frightful Return", "life", "theirs").value < 0.95


def test_a_win_as_the_one_opponent_loses_is_no_win_more():
    """Shinryu: "when the chosen player loses the game, you win the game": with two
    players the game is won already (CR 104.2a)."""
    card = testkit.test_card("Zenos yae Galvus // Shinryu, Transcendent Rival")
    (won,) = card_effect_event_links(card)
    assert events_impact.zero_word(card, won, LIMITED) == events_impact.WON_ALREADY
    assert not events_impact.zero_word(card, won, BOARDS["commander"])
