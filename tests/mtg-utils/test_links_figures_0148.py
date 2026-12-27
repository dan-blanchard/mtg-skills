"""What phase v0.148.0's records changed in the numbers, mended by the shape (digest
G743): each figure is worked by hand from the card's text and the data files, beside
the plain card it must read like."""

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import how_many, ways
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import ways_inputs as wi
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.enters import ONE_EACH, card_enter_links
from mtg_utils._card_ir.paid_costs import ANY_NUMBER, cost_count
from mtg_utils.testkit import test_card

LIMITED, BRAWL = im.LIMITED, im.BRAWL


def _figures(name: str, family: str, board: im.Board = LIMITED) -> dict:
    """The parts of one family's number on a real card that are not nothing."""
    fam = fm.by_name(family)
    return {
        f.part: f.value
        for f in fm.figures_of(fam, test_card(name), board, None)
        if f.value
    }


# --- a cost's count is a number, a word or a quantity (G743 (1)) ---------------------


@pytest.mark.parametrize(
    ("count", "asked"),
    [
        (2, 2),
        (ANY_NUMBER, ANY_NUMBER),
        ("X", ANY_NUMBER),
        ("any-number", ANY_NUMBER),
        ({"type": "Fixed", "value": 3}, 3),
        ({"type": "Ref", "qty": {"type": "Variable", "name": "X"}}, ANY_NUMBER),
        (None, 0),
    ],
)
def test_one_reader_of_a_costs_count(count: object, asked: int) -> None:
    # synthetic: the forms phase writes a cost's count in
    assert cost_count({"type": "Exile", "count": count}) == asked


def test_an_x_paid_in_cards_stops_no_cast() -> None:
    # "exile X cards from your graveyard": X may be 0 (CR 107.3a), so nothing can lack
    pyre = _figures("Harvest Pyre", "leave", BRAWL)
    assert 0.53 < pyre["theirs"] < 0.57  # any kill at two mana on Brawl: .549
    scrying = _figures("Skeletal Scrying", "draw", BRAWL)
    assert 1.4 < scrying["yours"] < 1.6
    life = _figures("Skeletal Scrying", "life", BRAWL)
    assert life["yours"] == pytest.approx(-scrying["yours"])


# --- a payment's row names the cards it was counted on (G743 (2), G723) --------------


def test_a_card_reads_the_row_it_was_counted_on() -> None:
    fire, exhale = test_card("Dragon's Fire"), test_card("Caustic Exhale")
    assert wi.given_row("Behold:Dragon", fire["oracle_id"]) == "Reveal:Dragon"
    assert wi.given_row("Behold:Dragon", exhale["oracle_id"]) == "Behold:Dragon"
    assert ways.other_payment(fire).row == "Reveal:Dragon"
    # .8 x .651 (3 damage at two mana) + .2 (AFR's Dragons) x .71 (nearly any kill)
    assert 0.65 < _figures("Dragon's Fire", "leave")["theirs"] < 0.67


# --- the two halves of an "instead", each on its turns (G743 (3)) ---------------------


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # 4 x .641 of seen copies cast, 1 more on the turns you attacked (.84 of them)
        ("Arrow Storm", LIMITED, 2.95, 3.2),
        ("Arrow Storm", BRAWL, 1.95, 2.15),  # 4.84 x .429
        # 2 more with seven cards in your graveyard, on one cast of five
        ("Lightning Surge", LIMITED, 2.65, 2.95),
        ("Lightning Surge", BRAWL, 1.75, 1.95),
    ],
)
def test_an_instead_is_paid_on_its_turns(
    name: str, board: im.Board, low: float, high: float
) -> None:
    aimed = _figures(name, "life", board)["aimed"]
    assert low < aimed < high


# --- what follows an option that does a thing of its own (G743 (5)) ------------------


# invariant: a repin; the readers' rates, already on the base, moved this figure
@pytest.mark.parametrize(
    ("name", "least"), [("Unlucky Cabbage Merchant", 0.4), ("Dermoplasm", 0.8)]
)
def test_the_card_leaves_as_often_as_the_option_is_taken(
    name: str, least: float
) -> None:
    # "you may search ... If you do, put this creature on the bottom": the numbers
    # count the search, and it brings the loss
    parts = _figures(name, "leave")
    assert "yours, if aimed at your own" not in parts
    assert parts["yours"] > least


def test_the_merchant_goes_as_often_as_its_land_comes() -> None:
    # as often as its own Food is eaten (.62 of them in Avatar's decks, its 1.486 life /
    # 3 = .50 a seen copy) while the Merchant is still there (.82): limited .43; Brawl,
    # at the .51 the average deck of every limited set eats, .37
    assert 0.38 < _figures("Unlucky Cabbage Merchant", "leave")["yours"] < 0.5
    assert 0.355 < _figures("Unlucky Cabbage Merchant", "leave", BRAWL)["yours"] < 0.42


@pytest.mark.parametrize("name", ["Puppet Master", "Squirrel Sanctuary"])
def test_a_price_you_may_pay_for_a_return_stays_your_choice(name: str) -> None:
    # "you may pay ... If you do, return this": the price buys the return itself
    links = card_leave_links(test_card(name))
    assert links
    assert not any(link.follows_option for link in links)


# --- "for each player, choose up to one target" is one a player (G743 (9)) -----------


def test_one_target_of_each_player_is_no_count_of_them_all() -> None:
    # one creature card a player's graveyard at most (CR 601.2c): your own and one
    # opponent's, each where there is one; it read every creature card of them all
    links = card_enter_links(test_card("Afterlife from the Loam"))
    assert [link.count for link in links] == [ONE_EACH]
    for board, low, high in ((LIMITED, 0.7, 1.3), (BRAWL, 0.5, 0.95)):
        found = _figures("Afterlife from the Loam", "enters", board)
        assert low < found["yours creature"] < high


# --- a filter that spares nothing, or names a creature among others (G743 (7), (13)) -


def test_a_sweep_that_spares_commanders_is_read_whole() -> None:
    whole = _figures("Slash the Ranks", "leave")
    wrath = _figures("Damnation", "leave")
    assert whole["theirs"] > 0.75 * wrath["theirs"]
    assert whole["yours"] > 0.75 * wrath["yours"]


def test_counters_on_creatures_or_vehicles_land_on_your_creatures() -> None:
    # two counters on every creature of yours in one arm of two: worth more than the
    # look at a card beside it, on either board
    for board in (LIMITED, BRAWL):
        assert sum(_figures("Ao, the Dawn Sky", "boost", board).values()) > 1.5


# --- both halves of what each side does (G743 (11), (10)) ----------------------------


@pytest.mark.parametrize(
    ("name", "sign"),
    [
        ("Syphon Soul", 1),  # each OTHER player loses 2, you gain as much
        ("Cruel Ultimatum", 1),  # "then [target opponent] loses 5 life"
        ("Archon of Cruelty", 1),
        ("Keen Duelist", -1),  # you each lose life
        ("Karazikar, the Eye Tyrant", -1),
    ],
)
def test_the_opponents_half_of_a_life_line(name: str, sign: int) -> None:
    life = _figures(name, "life", BRAWL)
    assert life["theirs"] > 0.3
    assert life["yours"] == pytest.approx(sign * life["theirs"])


def test_an_even_swing_is_not_nothing() -> None:
    # "you and that player each gain that much life"
    life = _figures("Angel of Destiny", "life", BRAWL)
    assert life["yours"] == pytest.approx(-life["theirs"])


# invariant: a repin; the readers' rates, already on the base, moved Vengeance Mission
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # one a creature's death, two in the end: .8 deaths it sees x (1 + .7), the .7
        # HIGH for seven counters
        ("Vengeance Mission", 1.0, 1.45),
        ("Geth's Verdict", 0.55, 0.6),  # 1 life x the share cast at two mana, .583
        ("Scarring Memories", 1.45, 1.52),  # 3 life x .495
    ],
)
def test_that_player_is_the_one_the_line_before_named(
    name: str, low: float, high: float
) -> None:
    assert low < _figures(name, "life", BRAWL)["theirs"] < high


def test_you_each_put_the_card_into_your_hand() -> None:
    cards = _figures("Keen Duelist", "draw", BRAWL)
    assert cards["yours"] == pytest.approx(cards["theirs: cards gained"])


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Divine Gambit", 0.44, 0.52),  # .583 cast x the creatures among permanents
        ("Metamorphose", 0.56, 0.6),
        ("Fold into Aether", 0.3, 0.4),
        ("Hunted Wumpus", 0.33, 0.5),
    ],
)
def test_what_another_player_puts_in_is_theirs(
    name: str, low: float, high: float
) -> None:
    # under the control of the player told to put it (CR 110.2a): a cost of yours
    found = _figures(name, "enters", BRAWL)
    assert low < found["theirs creature"] < high
    assert not any(part.startswith(("yours", "cards put")) for part in found)


def test_each_opponent_puts_one() -> None:
    # Commander's three opponents each put one; the one an answer names puts one
    each = [_figures("Hunted Wumpus", "enters", b) for b in (BRAWL, im.COMMANDER)]
    one = [_figures("Divine Gambit", "enters", b) for b in (BRAWL, im.COMMANDER)]
    assert each[1]["theirs creature"] > 2.5 * each[0]["theirs creature"]
    assert one[1]["theirs creature"] < 1.5 * one[0]["theirs creature"]


def test_an_aura_the_other_player_returns_is_theirs() -> None:
    assert not _figures("Traveling Plague", "enters", BRAWL)


# --- "that permanent" is the target the sentence before named (G743 (6)) -------------


def test_the_first_target_named_is_the_one_dealt_damage() -> None:
    # target creature of theirs loses its abilities; yours deals its power to it
    parts = _figures("Flourishing Grapple", "leave", BRAWL)
    assert not any(part.startswith("yours") for part in parts)
    assert 0.25 < parts["theirs"] < _figures("Bushwhack", "leave", BRAWL)["theirs"]


# --- a choice between two places that both take it away (G743 (8)) -------------------


def test_either_place_takes_the_permanent_away() -> None:
    # "Its owner may put it on top of their library. ... If they didn't ..., they put
    # it on the bottom": it takes as many as any removal of a nonland permanent at three
    # mana (.52 to .57), each away for .65 to .70 of its turns, its owner choosing
    clash = card_leave_links(test_card("Clash of Elements"))
    assert any(link.certain for link in clash)
    found = _figures("Clash of Elements", "leave", BRAWL)
    assert 0.34 < found["theirs"] < 0.40


# --- how many a search found, and a count no file holds (G743 (12)) ------------------


def test_those_cards_are_as_many_as_the_search_found() -> None:
    # 9 in 20: "put those cards into your hand", two basic lands x the share cast
    assert 0.4 < _figures("Druid of the Emerald Grove", "draw", BRAWL)["yours"] < 0.55


def test_a_deed_no_file_counts_makes_no_token() -> None:
    sisko = test_card("Captain Benjamin Sisko")
    for family in ("body", "token body"):
        assert not _figures("Captain Benjamin Sisko", family, BRAWL)
        rows = fm.rows_by_face(fm.by_name(family), sisko, BRAWL, parts=False)
        assert {row["why"] for _link, row in rows} == {how_many.NOBODY_COUNTS}


# --- as many as died this turn, each a Food (G743; the order's fault 7) --------------


def test_a_food_for_each_creature_of_theirs_that_died() -> None:
    # 3 life x the share cast x how many of theirs died that turn (about .2 on
    # limited, either side's less yours) x the .75 of Foods eaten; it read one Food
    for board in (LIMITED, BRAWL):
        assert 0.2 < _figures("Supper for Spiders", "life", board)["yours"] < 0.5


# --- the whole pool reads without a crash --------------------------------------------


def test_a_trigger_whose_mode_carries_facts_is_read() -> None:
    # "Whenever a permanent entering causes a triggered ability to trigger, counter that
    # ability": no spell is stopped, and nothing raises
    assert not _figures("Strict Proctor", "countering", BRAWL)
