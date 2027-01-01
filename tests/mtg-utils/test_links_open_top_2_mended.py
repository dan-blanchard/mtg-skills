"""What the two reviewers of the joined line of open-top-2 found (ADR-0070's amendment of
2026-12-31, "what a boost's life is paid with"). Each range stands round a figure worked
by hand from the card's text and its own logged uses."""

from __future__ import annotations

from mtg_utils import testkit
from mtg_utils._analysis.links import errs
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.draw_impact import HALF_ARE_PLAYED
from mtg_utils._analysis.links.families import (
    LIFE_POINTS,
    WIN_POINTS,
    Figure,
    by_name,
    rows_of,
)
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout

LIMITED = BOARDS["limited"]
LIFE, PRICES = "yours, a trick's lifelink", "prices"
HASTE = "theirs, attacks of your creatures it gives haste"


def _figures(card: dict, part: str, family: str = "boosts") -> list[Figure]:
    return [
        one
        for read in card_readout(card, LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part.startswith(part)
    ]


def _figure(card: dict, part: str, family: str = "boosts") -> float:
    return sum(one.value for one in _figures(card, part, family))


def test_a_price_is_not_held_under_the_points_of_a_line_that_gains_life():
    """Civil Servant taps another Citizen on .37 attacks a copy seen for +1/+0 and
    lifelink: that creature's block, 1.15 points, is .42, for .05 points and .77 life
    (at the points alone the price was cut to .05)."""
    servant = testkit.test_card("Civil Servant")
    assert -0.48 < _figure(servant, "yours: creatures tapped", PRICES) < -0.36


def test_energy_is_paid_for_its_own_attack():
    """Voltstorm Angel: .69 payments a cast copy, .27 of them on the turn it comes, when
    it cannot attack: kept for the next combat on the .53 it is still out. (.42 + .14) x
    .734 cast x .7 that deal their damage x 4 = 1.15; the average creature's .42 attacks
    would be .5, every payment 1.4."""
    angel = testkit.test_card("Voltstorm Angel")
    assert 1.0 < _figure(angel, LIFE) < 1.35


def test_two_creatures_that_both_get_it_add_up():
    """Ballroom Brawlers and another creature "both gain your choice of first strike or
    lifelink": .725 logged attacks x .7 x (3 of its own + 2.2 of the average other one)
    = 2.65; the first strike of the same choice adds nothing."""
    brawlers = testkit.test_card("Ballroom Brawlers")
    assert 2.4 < _figure(brawlers, LIFE) < 2.8
    branches = {(x.keywords, x.either) for x in card_boost_links(brawlers)}
    assert len(branches) == len({either for _keywords, either in branches}) == 2


def test_two_targets_of_one_instruction_gain_it_where_both_attack():
    """Tale of Tinúviel's last chapter, .36 of the copies: two creatures of 2.2 power,
    the first on the .57 of those turns with an attack, the second on the .27 with a
    second attacker, .7 of them deal their damage: .47 (one alone .32)."""
    tale = testkit.test_card("Tale of Tinúviel")
    assert 0.39 < _figure(tale, LIFE) < 0.55


def test_of_two_options_the_better_is_read_at_every_use_and_the_other_is_said():
    """Butcher of the Horde gains vigilance, lifelink or haste on .632 logged uses:
    each option is asked for all of them, never for a share beside another. Its 5 power
    x .7 x .632 = 2.2 life, over .97 life of haste's attacks, which the sheet names."""
    butcher = testkit.test_card("Butcher of the Horde")
    (life,) = _figures(butcher, LIFE)
    assert 1.9 < life.value < 2.5
    assert _figure(butcher, HASTE) == 0
    assert any("haste's attacks, 0.9" in word for word in life.words)


# invariant: a group's lifelink is read on every attacker; no test held it
def test_a_lifelink_all_your_creatures_gain_is_every_attackers():
    """Sorin, Solemn Visitor: 1.08 logged uses x .95 attackers a turn x .7 x (2.2 + 1)
    = 2.3, one attacker 1.35. The Wind Crystal, held for a turn with an attack: .65 x
    1.7 of them x .7 x 2.2 = 1.7, one attacker 1.0."""
    sorin = testkit.test_card("Sorin, Solemn Visitor")
    assert 1.8 < _figure(sorin, LIFE) < 2.9
    crystal = testkit.test_card("The Wind Crystal")
    assert 1.4 < _figure(crystal, LIFE) < 2.1


def _says(card: dict, part: str, family: str, err: errs.Err) -> bool:
    """Whether the card's figure says which way it errs, by ``err``."""
    (figure,) = _figures(card, part, family)
    return any(err.why in word and err.way in word.lower() for word in figure.words)


def _lines(card: dict, family: str) -> dict[tuple[str, ...], tuple]:
    """What each line of ``family`` prints: its parts by the keywords it gives."""
    return {
        tuple(getattr(link, "keywords", ())): row.get("parts", ())
        for link, row in rows_of(by_name(family), card, LIMITED, parts=True)[0]
    }


def test_one_option_of_a_choice_says_so_and_its_life_is_on_its_own_line():
    """Ezrim, Agency Chief gains ONE of vigilance, lifelink and hexproof: the life, 2.0,
    is at most, and stands on the lifelink's line alone; vigilance's holds the points
    that keyword is worth, .11 (ruling G808). Voltstorm Angel's is one of two modes."""
    ezrim = testkit.test_card("Ezrim, Agency Chief")
    (life,) = _figures(ezrim, LIFE)
    assert any("one of 3 options" in one and "at most" in one for one in life.words)
    (mode,) = _figures(testkit.test_card("Voltstorm Angel"), LIFE)
    assert any("one of 2 options" in one for one in mode.words)
    lines = _lines(ezrim, "boost")
    assert lines[("lifelink",)] == (("", LIFE_POINTS, life.value),)
    ((_side, unit, points),) = lines[("vigilance",)]
    assert unit == WIN_POINTS
    assert 0.05 < points < 0.2


# invariant: only a choice's life is said to be one option
def test_a_lifelink_that_is_no_choices_says_nothing_of_one():
    """Civil Servant gives +1/+0 AND lifelink: no option of anything."""
    (life,) = _figures(testkit.test_card("Civil Servant"), LIFE)
    assert not any("options of a choice" in one for one in life.words)


def test_cards_taken_as_played_are_said():
    """Tinybones, Bauble Burglar: half of the .62 cards exiled, and the line says so."""
    tinybones = testkit.test_card("Tinybones, Bauble Burglar")
    (cards,) = _figures(tinybones, "yours", "card draw")
    assert HALF_ARE_PLAYED in cards.words


def test_an_ability_handed_to_a_kind_is_stated_and_low():
    """Great Divide Guide: read on itself alone, .90, where 1.4 mana a copy were spent
    beyond the lands: the other Allies tap too. Spara's Adjudicators hands to a land it
    is not."""
    guide = testkit.test_card("Great Divide Guide")
    (mana,) = _figures(guide, "had a use", "mana")
    assert mana.status == "stated"
    assert _says(guide, "had a use", "mana", errs.HANDED_TO_ITS_KIND)
    other = testkit.test_card("Spara's Adjudicators")
    found = {
        err
        for link, _row in rows_of(by_name("mana"), other, LIMITED)[0]
        for err in errs.of_link(link, other, LIMITED)
    }
    assert errs.HANDED_TO_ITS_KIND not in found


def test_figures_read_at_an_average_say_which_way_they_err():
    """Roxanne's second mana (.61 spent a copy, .90 read), Labship's artifact that is no
    creature (1.6 to 2.4 by hand, 3.5 read), a spell that waits for a large attack
    (1.1 to 1.2 by hand for Settle the Wreckage, .80 read), and a copy of a card that
    was perhaps never exiled (Mardu Siegebreaker)."""
    for name, part, family, err in (
        ("Roxanne, Starfall Savant", "had a use", "mana", errs.TAPPED_FOR_MORE),
        (
            "Synthesizer Labship",
            "yours",
            "bodies made (no token)",
            errs.NO_CREATURE_YET,
        ),
        ("Settle the Wreckage", "theirs", "removal", errs.WAITS_FOR_MORE),
        ("Aetherize", "theirs", "removal", errs.WAITS_FOR_MORE),
        ("Mardu Siegebreaker", "yours", "tokens", errs.NOTHING_EXILED),
        (
            "Mardu Siegebreaker",
            "yours",
            "creature tokens' bodies",
            errs.NOTHING_EXILED,
        ),
    ):
        assert _says(testkit.test_card(name), part, family, err), name


def test_the_share_a_line_is_read_at_holds_the_share_that_finds_its_target():
    """Synthesizer Labship's trigger comes with nothing to aim at too: 2.53 a copy, and
    another artifact is there on about .65 of them, .94 by the average deck."""
    labship = testkit.test_card("Synthesizer Labship")
    (made,) = _figures(labship, "yours", "bodies made (no token)")
    assert any("counted: 2.53 a copy, read at 0.62 of it" in one for one in made.words)


def test_a_payments_line_shows_what_the_card_counts():
    """Call of the Ring: 2 life on .7 of 3.1 offers, -4.3; the line printed every offer,
    -6.2."""
    ring = testkit.test_card("Call of the Ring")
    (life,) = _figures(ring, "yours", "life")
    ((_side, _unit, line),) = _lines(ring, "life")[()]
    assert -5 < life.value < -3.5
    assert abs(line - life.value) < 1e-9
