"""What the logs' counts of 2026-12-31 say of a sweep's own side, of three lines, of the
Flares and of an Adventure's halves (ADR-0070, 2026-12-31-what-your-own-sweep-takes)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.card_reads import part_of
from mtg_utils._analysis.links import own_casts, own_counts
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout

LIMITED = BOARDS["limited"]
UNCOUNTED = replace(LIMITED, own_counts=False)


def _figures(name: str, family: str, board=LIMITED) -> dict[str, tuple[float, str]]:
    return {
        one.part: (one.value, " ".join(one.words))
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in reversed(read.figures)
    }


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # casts a copy x creatures of yours a cast, both the card's own
        ("No Witnesses", 0.59, 0.72),  # .551 x 1.19 = .66 (1.16 by the average board)
        ("Fire Magic", 0.31, 0.38),  # .672 x .51 = .34: no share for its mode again
        # two exclusive arms, -2/-2 and "destroy instead", are one cast: .497 x 1.02
        ("Withering Curse", 0.46, 0.56),
        ("Massacre Girl", 1.1, 1.4),  # .74 casts of her kind x 1.69, thin
        # .824 casts x .37; read ahead (CR 702.155b): chapter I comes on .543
        ("The Elder Dragon War", 0.27, 0.34),
        # .526 casts x .37, "an additional -2/-2" with it: .49 with that added again
        ("Glistening Deluge", 0.16, 0.23),
        # .669 casts x .36: they hold the ones that gave no artifact up ("when you do")
        ("Lithobraking", 0.21, 0.28),
    ],
)
def test_a_sweep_takes_of_yours_what_its_own_casts_took(name, low, high):
    value, words = _figures(name, "removal")["yours"]
    assert low < value < high
    assert "creatures of yours a cast" in words
    assert (": thin" in words) == (name == "Massacre Girl")


def test_a_sweep_nobody_counted_takes_its_kinds_share_of_our_reading():
    """Blasphemous Act's 13 damage spares nothing: a full sweep's .53 of 1.25, and not
    what 4 damage leaves (CR 120.6)."""
    value, words = _figures("Blasphemous Act", "removal")["yours"]
    before = _figures("Blasphemous Act", "removal", UNCOUNTED)["yours"][0]
    assert 0.5 < value / before < 0.57
    assert "counted on others of its kind" in words


# invariant: what a sweep takes of theirs was counted before and does not move
@pytest.mark.parametrize("name", ["No Witnesses", "Fire Magic", "Blasphemous Act"])
def test_their_side_of_a_sweep_stands(name):
    """1.55, 1.62 and 1.80 creatures of theirs a copy, as before."""
    assert 1.5 < _figures(name, "removal")["theirs"][0] < 1.85


def test_a_sweep_that_comes_later_than_its_cast_says_it_is_not_counted():
    """Karn's Sylex is paid for turns after it is cast: 1.24 stands, and says HIGH."""
    value, words = _figures("Karn's Sylex", "removal")["yours"]
    assert 1.15 < value < 1.35
    assert "HIGH: of yours not counted" in words


def test_a_sweep_that_returns_yours_keeps_the_share_of_a_return():
    """Crush of Tentacles returns every creature ("nonland" narrows none): .432 casts x
    1.47 = .63 of yours, each at the .56 a returned one is read at."""
    assert 0.31 < _figures("Crush of Tentacles", "removal")["yours"][0] < 0.40


def test_a_counted_spells_further_sweep_takes_and_says_nothing():
    """Glistening Deluge's "additional -2/-2" is in the count of its first -1/-1."""
    first, further = (
        own_counts.swept_yours(link, LIMITED)
        for link in card_leave_links(testkit.test_card("Glistening Deluge"))
    )
    assert first is not None
    assert further is not None
    assert (first.a_cast or 0) > 0
    assert "of yours a cast" in first.word
    assert (further.a_cast, further.word) == (0, "")


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # our reading x the share left on the counted cards of its kind: Orcus's X
        # shrink, one of two modes, 1.59 x .32 = .50, Restricted Office's door
        # (CR 709.5d) .364 x .37
        ("Orcus, Prince of Undeath", 0.45, 0.57),
        ("Restricted Office", 0.12, 0.16),
        ("Spiteful Banditry", 0.5, 0.65),  # 1.23 x .47
    ],
)
def test_a_sweep_that_comes_with_its_cast_untimed_takes_its_kinds_share(
    name, low, high
):
    value, words = _figures(name, "removal")["yours"]
    assert low < value < high
    assert "of our reading" in words


def test_a_sweep_told_by_a_combat_keeps_the_board_and_says_high():
    value, words = _figures("Fight to the Death", "removal")["yours"]
    assert value > 1.0
    assert "HIGH: of yours not counted" in words


def test_a_sagas_loss_a_cast_is_brought_to_a_use_of_its_first_chapter():
    """Summon: Leviathan: .594 casts, .672 uses of chapter I: 1.243 a cast is 1.10 a
    use, .405 of yours a copy (.458 as it stood)."""
    assert 0.38 < _figures("Summon: Leviathan", "removal")["yours"][0] < 0.43


def test_a_permanent_is_given_up_as_often_as_one_was():
    """Zoyowa Lava-Tongue: a creature on .285 of her triggers' .198: .057, and the
    other kinds it may be by the same share."""
    figures = _figures("Zoyowa Lava-Tongue", "removal")
    assert 0.045 < figures["theirs"][0] < 0.07
    assert figures["theirs: artifact, alternative to its creature"][0] < 0.06


# invariant: neither figure moves from the base; each guards an arm of the code
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # Kozilek's Return's trigger is no further part of its spell's count: .372
        # (.31 where it is taken for one)
        ("Kozilek's Return", 0.35, 0.40),
        # "with mana value of the chosen quality": the narrowed kind's share, .334
        # (.48 by the full sweep's)
        ("Extinction Event", 0.30, 0.37),
    ],
)
def test_a_further_trigger_and_a_narrowed_sweep_keep_their_own_shares(name, low, high):
    assert low < _figures(name, "removal")["yours"][0] < high


# invariant: only the life arm of an offer reads the share that was counted as life
def test_the_share_that_was_life_is_no_share_of_the_cards_given():
    assert "theirs: cards lost" not in _figures("Zoyowa Lava-Tongue", "card draw")


# invariant: a sweep nobody times and nobody counted is no part of another's count
def test_a_sweep_of_no_counted_card_is_not_taken_for_a_further_part():
    """Black Sun's Zenith puts X -1/-1 counters on each creature: yours stand."""
    assert _figures("Black Sun's Zenith", "removal")["yours"][0] > 0.3


def test_the_kind_of_a_sweep_is_read_from_its_facts():
    def kind(name: str) -> str:
        link = next(
            one
            for one in card_leave_links(testkit.test_card(name))
            if one.reach == "all"
        )
        return own_counts._sweep_kind(link, LIMITED)

    assert kind("Crush of Tentacles") == kind("Blasphemous Act") == "full"
    assert kind("Fire Magic") == "mode"
    assert kind("Massacre Girl") == "shrink:1"
    assert kind("Karn's Sylex") == "counted"  # mana value X or less


def test_an_opponent_takes_the_three_on_the_share_that_was_logged():
    """Zoyowa Lava-Tongue: .77 end steps after a descent x .47 x 3 = 1.08 (the
    condition value that stood for their answer gives 1.61)."""
    value, words = _figures("Zoyowa Lava-Tongue", "life")["theirs"]
    assert 0.95 < value < 1.2
    assert "their life on 0.47" in words


def test_an_attack_trigger_is_paid_as_often_as_its_robot_was_made():
    """Dyadrine: 1.045 attacks x .38 x .95 = .38 cards, from .70."""
    assert (
        0.33 < _figures("Dyadrine, Synthesis Amalgam", "card draw")["yours"][0] < 0.42
    )


def test_a_flare_is_paid_with_the_creature_as_often_as_it_was():
    """Flare of Malice: .725 casts x .56 = .41 creatures given up, from .11."""
    assert 0.35 < _figures("Flare of Malice", "removal")["yours: paid"][0] < 0.46


def test_two_modes_counted_together_are_shared_by_both():
    """Decoy Ploy brought 1.60 cards a cast, whichever modes it took: .523 x 1.60 =
    .84, less the twentieth no draw delivers."""
    assert 0.72 < _figures("Decoy Ploy", "card draw")["yours"][0] < 0.88
    ploy = testkit.test_card("Decoy Ploy")
    for link in card_draw_links(ploy):  # and where the card is read for one mode alone
        alone = part_of(ploy, link.option)
        got = own_counts.size_of_a_use(alone, link, LIMITED, "cards")
        assert got == pytest.approx(1.6 / 2, abs=0.01)


def test_a_front_turns_over_as_often_as_its_own_id_was_logged():
    """Ayara, Widow of the Realm: {5}{R/P} paid on .195 of the copies seen, .164 turned;
    the id of the printed line is another card's (.001)."""
    ayara = testkit.test_card("Ayara, Widow of the Realm")
    face = "Ayara, Widow of the Realm"
    uses = [own_counts.use(ayara, f"{face}|{n}") for n in range(2)]
    (turning,) = [one for one in uses if one is not None and one.accepted is not None]
    assert 0.18 < sum(turning.uses) < 0.21
    assert 0.155 < sum(turning.uses) * turning.taken < 0.175


@pytest.mark.parametrize("by_turn", [True, False])
def test_an_adventure_is_first_cast_as_each_half_as_often_as_it_was(
    by_turn, monkeypatch
):
    """Callous Sell-Sword: .494 of the copies first cast from the hand were Burn
    Together, with both on one turn the spell first (CR 716.3d); too few copies to say
    when, the same share on its kind's turns."""
    card = testkit.test_card("Callous Sell-Sword")
    whole = own_counts.of(card)
    assert whole is not None
    if not by_turn:
        monkeypatch.setitem(
            own_counts.table()["meta"], "own_curve_copies", whole.copies + 1
        )
    creature, spell = own_casts.halves(card, LIMITED)
    first, half = sum(creature.arrival.casts), sum(spell.arrival.casts)
    assert 0.48 < half / (first + half) < 0.51
    assert abs(first + half - sum(whole.casts)) < 0.01
    turns = spell.arrival.casts[1:][: len(whole.half)]
    on_its_own_turns = turns == pytest.approx(whole.half)
    assert on_its_own_turns is by_turn


def _halves_casts(name: str) -> tuple[float, float, float]:
    """The first casts a copy of the permanent and of the spell half, and the permanent's
    casts after its spell."""
    creature, spell = own_casts.halves(testkit.test_card(name), LIMITED)
    return tuple(
        sum(casts)
        for casts in (
            creature.arrival.casts,
            spell.arrival.casts,
            creature.arrival.later,
        )
    )


def test_a_land_with_an_adventure_is_parted_by_its_own_plays_and_casts():
    """Ishgard: the land is played and never cast (CR 305.1, 716.3); of the .769 uses
    a copy, .163 were Faith & Grief: .125 (its kind's row gives .269)."""
    assert 0.12 < _halves_casts("Ishgard, the Holy See")[1] < 0.14


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # casts a copy x the share that was the Omen, the card's own, by the cast lists
        # of games whose deck holds one copy
        ("Bloomvine Regent", 0.29, 0.33),  # .844 x .367 = .31 (.438 by its kind)
        ("Marang River Regent", 0.15, 0.17),  # .724 x .222 = .161 (.258)
        # its creature has flash: by what arrived, .625 x .449, and never x .758
        ("Whirlwing Stormbrood", 0.24, 0.29),
        # an Adventure whose creature has flash, by arrivals too: .710 x .826 = .587
        # (.651 by the lists), and .852 x .954 = .813 (.849)
        ("Horned Loch-Whale", 0.57, 0.61),
        ("Brazen Borrower", 0.795, 0.83),
    ],
)
def test_a_spell_half_is_cast_by_the_cards_own_share(name, low, high):
    assert low < _halves_casts(name)[1] < high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # the spells a copy x the share of them the creature was cast after
        ("Ratcatcher Trainee", 0.54, 0.59),  # .730 x .783 = .57 (.50 by its kind)
        ("Ardenvale Tactician", 0.38, 0.51),  # .6 of its spells, not .8
        ("Brazen Borrower", 0.40, 0.47),  # .813 x .559 = .45: flash, by arrivals
    ],
)
def test_a_permanent_follows_its_adventure_by_the_cards_own_share(name, low, high):
    assert low < _halves_casts(name)[2] < high


# invariant: a sweep of one player's side loses you nothing unless aimed at yourself
def test_a_sweep_of_one_players_side_stands_as_it_was():
    """Contagion Engine, "-1/-1 counter on each creature target player controls": .37
    if aimed at your own, and no count of a loss laid on it."""
    (value, words) = _figures("Contagion Engine", "removal")[
        "yours, if aimed at your own"
    ]
    assert 0.33 < value < 0.42
    assert "of yours" not in words


# invariant: a board that reads no card's own counts reads the average board's side
def test_another_board_keeps_the_average_boards_reading():
    """No Witnesses: .67 casts of its kind x the 2.1 creatures of an average side."""
    value, words = _figures("No Witnesses", "removal", UNCOUNTED)["yours"]
    assert 1.25 < value < 1.6
    assert "of yours" not in words
