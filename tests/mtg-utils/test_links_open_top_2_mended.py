"""What the two reviewers of the joined line of open-top-2 found (ADR-0070's amendment of
2026-12-31, "what a boost's life is paid with"). Each range stands round a figure worked
by hand from the card's text and its own logged uses."""

from __future__ import annotations

from mtg_utils import testkit
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.families import Figure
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
