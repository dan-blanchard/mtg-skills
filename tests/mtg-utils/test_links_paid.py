"""One use, one payment (``links/paid.py``): what an ability gives up of yours is counted
as often as what it buys is used, on real cards through the readout, limited and Brawl."""

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families, paid
from mtg_utils._analysis.links.ability_boost_impact import link_ability_boost
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, impact
from mtg_utils._analysis.links.labels import makes_you_sacrifice
from mtg_utils.testkit import test_card

CREATURES = "creatures removed"
GIVEN_UP = "cards of yours given up"


def _figures(name, board, unit):
    read = vr.card_readout(test_card(name), board)
    assert not read.errors
    return {f.part: f for fr in read.families for f in fr.figures if f.unit == unit}


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # all it buys is its own save, counted on the .085 of uses that met an answer
        # and paid for at each of its .866 (Brawl .753): .823 of them a creature, the
        # others an artifact where the board holds one (test_links_given_up)
        ("Vanguard of the Rose", 0.7125, 0.6331),
        # held for an artifact or enchantment to destroy, not sacrificed for nothing
        ("Cathar Commando", 0.540, 0.228),
        # an additional cost of a spell: paid at every cast, as its draw is
        ("Village Rites", 0.721, 0.573),  # cast only with a creature there
        # an ability used as often as its number says keeps its rate
        ("Goblin Bombardment", 0.984, 0.711),
    ],
)
def test_a_permanent_given_up_is_paid_once_a_use(name, limited, brawl):
    for board, want in ((LIMITED, limited), (BRAWL, brawl)):
        got = _figures(name, board, CREATURES)
        assert got[paid.PAID].value == pytest.approx(want, rel=0.01)
        assert not got.get("yours") or got["yours"].value == 0


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("name", "creatures", "want"),
    [
        # three other creatures a use (held to the boards that have them)
        # by hand .184 uses, .96 of them with a creature card in hand to put, x 3
        ("Akul the Unrepentant", 3, 0.529),
        # two a use: by hand .284 uses ({T}: CR 602.5a), three in four of them with a
        # creature card in the graveyard to target (CR 602.2b), x 2
        ("Whisper, Blood Liturgist", 2, 0.427),  # from the code
    ],
)
def test_a_price_of_n_creatures_is_n_creatures(name, creatures, want):
    got = _figures(name, LIMITED, CREATURES)[paid.PAID].value
    assert got == pytest.approx(want, rel=0.01)
    # what the readers that want the permanent gone read is one a use, found or not
    uses = impact(test_card(name), LIMITED, "yours", accepts=paid.is_payment)[0]
    assert 0.7 * creatures * uses < got < creatures * uses


def test_a_price_nobody_counted_is_charged_on_its_own_share(monkeypatch):
    # Furyblade Vampire's combat step ("you may discard a card. If you do, this
    # creature gets +3/+0") is no attack trigger: not the share counted on one attack
    # trigger (Inti, .82) but how often a step finds a card in hand (.9556, counted; the
    # condition value until counts3-b). 2.77 turns out, .83 of them the turn it comes,
    # when it cannot attack (CR 302.6) and nothing is bought: 1.94 x .9556 x .95 = 1.76.
    # A card is worth more than that turn of +3/+0, so it is not paid at all; so often it
    # would be, were a card worth nothing
    for board in (LIMITED, BRAWL):
        assert not _figures("Furyblade Vampire", board, GIVEN_UP)
    monkeypatch.setattr(paid, "_least_price", lambda _card, _unit: None)
    for board in (LIMITED, BRAWL):
        assert _figures("Furyblade Vampire", board, GIVEN_UP)
    got = _figures("Furyblade Vampire", LIMITED, GIVEN_UP)
    assert 1.7 < sum(f.value for f in got.values()) < 1.82


def test_the_card_itself_leaves_once_whichever_way():
    # Dauthi Voidwalker: its own sacrifice is the price, and it dies but once
    card = test_card("Dauthi Voidwalker")
    got = _figures("Dauthi Voidwalker", LIMITED, CREATURES)
    both = sum(f.value for p, f in got.items() if p in ("yours", paid.PAID))
    assert got[paid.PAID].value > 0
    assert both <= impact(card, LIMITED, "yours")[0] + 1e-9


@pytest.mark.parametrize("name", ["Ichor Explosion"])
def test_a_sweep_beside_a_price_keeps_its_own_loss(name):
    # the creature given up is none of those the sweep takes
    card = test_card(name)
    for board in (LIMITED, BRAWL):
        alone = impact(
            card, board, "yours", accepts=lambda link: not paid.is_payment(link)
        )[0]
        got = _figures(name, board, CREATURES)
        assert got["yours"].value == pytest.approx(alone)
        assert got[paid.PAID].value > 0


def test_the_figure_says_what_it_was_paid_for():
    got = _figures("Vanguard of the Rose", LIMITED, CREATURES)[paid.PAID]
    assert "paid for: protection" in vr_words(got)


def test_a_choice_is_paid_for_by_any_of_its_options():
    # Cankerbloom: "destroy target artifact" or "destroy target enchantment": as often as
    # either is there. Limited: .871 x (1 - (1 - .322 / .871)(1 - .335 / .871)); Brawl:
    # .753 with .148 and .102. Cathar Commando's one use for both kinds (.540, .228) is
    # the same question asked another way
    for board, want in ((LIMITED, 0.533), (BRAWL, 0.230)):
        got = _figures("Cankerbloom", board, CREATURES)[paid.PAID].value
        assert got == pytest.approx(want, rel=0.01)
        both = _figures("Cathar Commando", board, CREATURES)[paid.PAID].value
        assert got == pytest.approx(both, rel=0.03)


# invariant: a counter on each creature is no count of uses, before and after; the
# example of before (Undercity Necrolisk) is counted by its own counter now
def test_an_effect_that_hands_over_no_uses_keeps_the_abilitys_own_rate():
    # Aron, Benalia's Ruin: a +1/+1 counter on each creature of yours, as many as are out
    got = _figures("Aron, Benalia's Ruin", LIMITED, CREATURES)[paid.PAID]
    assert got.value == pytest.approx(0.393, rel=0.01)
    assert paid.OWN_RATE in vr_words(got)


# invariant: the prices no mend of 2026-12-25 may move, the two it does taken out
@pytest.mark.parametrize(
    ("name", "unit", "price", "low", "high"),
    [
        # "you may pay 1 life. If you do, return this enchantment": home .564 times
        ("Corpses of the Lost", "life points", "yours", -0.565, -0.5),
        # "{4}{W}{W}, Sacrifice this creature: search for an Equipment card": .111 found
        ("Honored Knight-Captain", CREATURES, paid.PAID, 0.1, 0.12),
        # "Sacrifice another creature: put a +1/+1 counter": .52 counters placed
        ("Undercity Necrolisk", CREATURES, paid.PAID, 0.5, 0.525),
        # "{1}{G}, {T}, Discard a card: return this creature": .485 uses x sometimes
        (
            "Bramble Familiar // Fetch Quest",
            GIVEN_UP,
            "yours: cards given up",
            0.12,
            0.15,
        ),
        ("Bramble Familiar // Fetch Quest", CREATURES, "yours", 0.13, 0.155),
    ],
)
def test_a_price_comes_as_often_as_what_it_buys(name, unit, price, low, high):
    assert low <= _figures(name, LIMITED, unit)[price].value <= high


@pytest.mark.parametrize(
    ("name", "uses", "met"),
    [
        # each uses the ability as often as its own line says, and saves its body on far
        # fewer: a use that met no answer is paid for too (CR 601.2h, 602.2b; G778 (1)).
        # Logged uses a copy: .52, .55, .29, .63, 1.20
        ("Vanguard of the Rose", 0.866, 0.085),
        ("Popular Egotist", 0.503, 0.076),
        # "sacrifice a token", which the board has to hold
        ("Prosperity Tycoon", 0.423, 0.064),
        ("Rakdos, the Muscle", 0.5625, 0.085),  # "only once each turn"
        ("Cartel Aristocrat", 0.950, 0.130),
    ],
)
def test_what_protects_its_own_card_is_paid_at_every_use(name, uses, met):
    creatures = _figures(name, LIMITED, CREATURES)[paid.PAID]
    others = _figures(name, LIMITED, "permanents removed (noncreature)")
    price = creatures.value + sum(
        f.value for part, f in others.items() if part.startswith(paid.PAID)
    )
    assert price == pytest.approx(uses, rel=0.01)
    assert price > 4 * met
    assert paid.SAVES_RATE in vr_words(creatures)


@pytest.mark.parametrize(
    ("name", "uses"),
    [
        # logged .78, .19 and none (its id is never logged)
        ("Guardian of New Benalia", 0.866),
        ("Mondo Gecko", 0.691),
        ("Witch-king of Angmar", 0.5625),
    ],
)
def test_a_discard_that_protects_its_own_card_is_paid_at_every_use(name, uses):
    # the hand holds a card to discard on .95 of those turns (Guardian .82 to .87)
    got = _figures(name, LIMITED, GIVEN_UP)["yours: cards given up"].value
    assert got == pytest.approx(0.95 * uses, rel=0.01)


def test_a_save_beside_another_option_is_one_more_thing_a_use_is_for():
    # "Choose one - Tap target permanent [...]; or Koma gains indestructible": .451 uses
    # tap something and .072 meet an answer, of the .62 its line says
    got = _figures("Koma, Cosmos Serpent", LIMITED, CREATURES)[paid.PAID]
    assert got.value == pytest.approx(0.470, abs=0.002)
    assert got.value > 0.4506
    assert paid.SAVES_RATE not in vr_words(got)


def test_a_save_of_the_others_is_no_save_of_its_own_card():
    # Selfless Spirit is sacrificed for your other creatures: one use, as it is counted
    got = _figures("Selfless Spirit", LIMITED, CREATURES)[paid.PAID]
    assert got.value == pytest.approx(0.16, rel=0.02)
    assert paid.SAVES_RATE not in vr_words(got)


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_drawback_is_no_purchase(board):
    """Yiazmat's "gains indestructible until end of turn. Tap it.": its own tap is what
    the save costs, not what the sacrifice buys, and the counted turns of a back that
    only comes show no leaving to save it from (G778 (2)): the price is 0, not the .061
    creatures and .029 artifacts the tap was paid with."""
    name = "Sidequest: Hunt the Mark // Yiazmat, Ultimate Mark"
    parts = {
        *_figures(name, board, CREATURES),
        *_figures(name, board, "permanents removed (noncreature)"),
    }
    assert not {part for part in parts if paid.PAID in part}
    # the line is read again: a zero answer, no gap
    card = test_card(name)
    (line,) = (
        one
        for one in ac.classify(families.card_row(card, board))
        if (one.face, one.unit) == ("Yiazmat, Ultimate Mark", 0)
    )
    assert line.cls == "A"
    assert not vr.card_readout(card, board).not_read


# invariant: a guard no test held; red with it taken out (.424 and .370)
@pytest.mark.parametrize(
    ("name", "unit", "part", "want", "twice"),
    [
        # "you may sacrifice another creature or artifact. If you do": the uses its
        # counters are counted on hold the chance already (G717): .605, not x .7 again
        ("Hei Bai, Spirit of Balance", CREATURES, paid.PAID, 0.605, 0.424),
        # "you may discard a land card. If you do, create a Wolf": .557 Wolves, x .95
        ("Pack Guardian", GIVEN_UP, "yours: cards given up", 0.529, 0.370),
    ],
)
def test_the_chance_of_a_payment_is_asked_once(name, unit, part, want, twice):
    got = _figures(name, LIMITED, unit)[part].value
    assert got == pytest.approx(want, rel=0.01)
    assert got > 1.2 * twice


def vr_words(figure):
    return " ".join(str(w) for w in figure.words)


# invariant: a deck that wants the sacrifice reads how often the outlet can make one
def test_a_page_that_wants_the_sacrifice_keeps_the_outlets_own_rate():
    card = test_card("Vanguard of the Rose")
    got = impact(card, LIMITED, "yours", accepts=makes_you_sacrifice)[0]
    assert got == pytest.approx(0.863, abs=0.005)


def test_a_payment_nobodys_number_uses_keeps_its_own_rate_and_says_so():
    card = test_card("Vanguard of the Rose")
    link = next(
        lk for lk in paid_links(card) if paid.bought(card, lk, LIMITED).uses is not None
    )
    assert paid.counted(card, LIMITED)(link, 1.0) == pytest.approx(0.7125, rel=0.01)
    named = _figures("Dauthi Voidwalker", LIMITED, CREATURES)[paid.PAID]
    assert paid.OWN_RATE in vr_words(named)


def paid_links(card):
    from mtg_utils._analysis.links.impact import counted_links

    return [lk for lk in counted_links(card, share="you") if paid.is_payment(lk)]


def _given_up(name, board):
    read = vr.card_readout(test_card(name), board)
    assert not read.errors
    figures = [f for fr in read.families for f in fr.figures]
    return sum(f.value for f in figures if f.part.startswith(paid.PAID) and f.value)


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
# invariant: another card for the two whose boost has a figure now
def test_a_price_nobody_counted_takes_nothing_of_yours(board):
    # "whenever you attack, you may sacrifice a Food. If you do, ...": the boost it buys
    # reads nothing (it also saves), so what it gives up is not paid on every attack
    assert not _given_up("Campsite Cuisine", board)


@pytest.mark.parametrize("name", ["Swashbuckler Extraordinaire", "Provisions Merchant"])
def test_a_price_is_paid_as_often_as_the_boost_it_buys(name):
    # "you may sacrifice a Treasure / a Food. If you do, ...": the boost on the ladder's
    # step of its firings (row W3.given), one permanent given up each time
    card = test_card(name)
    links = [lk for lk in card_boost_links(card) if lk.price]
    uses = max(link_ability_boost(lk, card, LIMITED).uses for lk in links)
    assert 0.15 < uses < 0.45
    assert _given_up(name, LIMITED) == pytest.approx(uses)
