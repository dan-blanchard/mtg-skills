"""Cards read wrongly, third part (ADR-0070's amendment "read wrongly, third part"): an
opened line gives no number in any family, the shapes opened, two counts mended. A hand
figure is casts per seen copy times the delivered share 0.95 times the cards one use
gives: 0.594 x 0.95 = 0.564 at six mana, 0.738 x 0.95 = 0.701 at four (limited)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import opened as op
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, bodies, impact
from mtg_utils._analysis.links.labels import is_removal
from mtg_utils._card_ir import open_lines as ol
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import _own_search_made, iter_typed_nodes
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_signals

GLYPHBRIDGE = "Unstable Glyphbridge // Sandswirl Wanderglyph"


def _figures(name: str, family: str) -> dict[str, float]:
    fam = fm.by_name(family)
    got = fm.figures_of(fam, test_card(name), LIMITED, None)
    return {f.part: f.value for f in got if f.value}


def _words(name: str) -> set[str]:
    return {line.word for line in op.open_lines(test_card(name)).values()}


@pytest.mark.parametrize(
    ("name", "family"),
    [
        ("Rosheen, Roaring Prophet", "draw"),
        ("Nahiri's Wrath", "leave"),
        (GLYPHBRIDGE, "leave"),
        ("Standstill", "draw"),
        ("Enduring Tenacity", "enters"),
    ],
)
def test_an_opened_line_gives_no_number(name: str, family: str) -> None:
    assert not _figures(name, family)


@pytest.mark.parametrize("name", ["Nahiri's Wrath", GLYPHBRIDGE])
@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_nor_to_the_tuner(name: str, board) -> None:
    assert impact(test_card(name), board, "theirs")[0] == 0


def test_nor_a_token_to_the_tuner() -> None:
    """The front's Cat, and the back's 0 ability on the turns he has turned over: .3 of
    the copies, .88 turns (R2E.walker.e8; 2.77 were he always turned)."""
    cat = bodies(test_card("Ajani, Nacatl Pariah"), LIMITED)
    assert cat == pytest.approx(0.87 + 0.88, abs=0.05)


# invariant: the labels read the card itself, on both trees
def test_what_the_line_is_about_stays_known() -> None:
    assert is_removal(test_card("Nahiri's Wrath"))


# invariant: a figure that is right as far as it goes stood on the base too
@pytest.mark.parametrize(
    ("name", "family"),
    [
        ("Rosheen, Roaring Prophet", "mill"),
        ("Mikey & Don, Party Planners", "draw"),
        ("Tamiyo, Field Researcher", "draw"),
        ("Zuko, Conflicted", "draw"),
        ("Town Greeter", "draw"),
        ("Spelunking", "draw"),
        ("Murder", "leave"),
    ],
)
def test_a_floor_stands(name: str, family: str) -> None:
    assert _figures(name, family)


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Standstill", op.WHO_CASTS),
        ("Oviya, Automech Artisan", op.COUNTERS_IF),
        ("Glorfindel, Dauntless Rescuer", "the +1/+1 beside its choice"),
        ("Zuko, Conflicted", "the 2 life lost beside its choice"),
    ],
)
def test_the_line_is_open_with_its_word(name: str, word: str) -> None:
    assert _words(name) == {word}
    row = fm.card_row(test_card(name))
    assert not row["errors"]
    assert word in {u.get("open") for u in row["units"]}


@pytest.mark.parametrize("name", ["Murder", "Waterbending Lesson", "Bounty Board"])
def test_a_line_read_rightly_is_whole(name: str) -> None:
    card = test_card(name)
    assert op.as_read(card, "draw") is card


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Curator of Destinies", 1.13, 0.81),
        ("Steam Augury", 1.40, 0.99),
        ("Fact or Fiction", 1.40, 0.99),
    ],
)
def test_a_split_pile_is_half_the_cards(
    name: str, limited: float, brawl: float
) -> None:
    card = test_card(name)
    assert di.cards_gained(card, LIMITED) == pytest.approx(limited, rel=0.02)
    assert di.cards_gained(card, BRAWL) == pytest.approx(brawl, rel=0.02)


# invariant: the code stays; the range now holds what it says
def test_one_more_is_one_card_and_a_look_at_each_exchanged() -> None:
    """One card, and a look (a quarter) at each card discarded and drawn again.

    Celes has no games of her own (a Commander product's card), so the exchange is
    Brass's Tunnel-Grinder's, 1.2 cards a cast by its log: 0.789 casts x 0.95
    x (1 + 1.2 x 0.25) = 0.97 on limited. The code states half of the hand.
    """
    celes = test_card("Celes, Rune Knight")
    assert 0.90 < di.cards_gained(celes, LIMITED) < 1.12
    assert 0.65 < di.cards_gained(celes, BRAWL) < 0.85


# invariant: "that many cards minus one" is no count of cards gained (Dark Deal's one
# card given up: test_links_judged_single_2)
def test_one_fewer_than_discarded_is_no_card() -> None:
    links = card_draw_links(test_card("Sycorax Commander"))
    assert links
    assert all(link.amount is None for link in links)


# invariant: the line is opened for its tokens' condition; its exile was learned
@pytest.mark.parametrize("name", ["Summoner's Sending"])
def test_what_stands_on_an_opened_line_is_still_learned(name: str) -> None:
    got = ac.classify(fm.card_row(test_card(name), LIMITED))
    assert [a.kinds for a in got if a.cls == "D"] == [("graveyard theirs",)]


# invariant: the discard every opponent makes was read before the line was opened
@pytest.mark.parametrize(
    ("name", "lost"),
    [("Entropic Battlecruiser", 0.458), ("Liliana, Waker of the Dead", 1.857)],
)
def test_the_discard_before_who_cannot_stands(name: str, lost: float) -> None:
    got = _figures(name, "draw")["theirs: cards lost"]
    assert got == pytest.approx(lost, rel=0.02)


# invariant: what is discarded is made good, so the card gains its one more
@pytest.mark.parametrize(
    ("name", "gained"),
    [
        ("Heartwarming Redemption", 0.70),
        ("Path of the Pyromancer", 0.64),
        (
            "Chandra, Flamecaller",
            1.314,
        ),  # shapes-7: a counted amount comes at every use
    ],
)
def test_the_hand_and_one_more_is_one_card(name: str, gained: float) -> None:
    assert _figures(name, "draw")["yours"] == pytest.approx(gained, rel=0.02)


# a look that keeps twice, and a pile that goes to your graveyard: fields phase fills
# and no link reads, open by their shape on whatever card holds them
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Choco, Seeker of Paradise", op.SECOND_KEEP),
        ("Wakanda Forever!", op.SECOND_KEEP),
        ("Sphinx of Clear Skies", op.PILE_REST),
    ],
)
# invariant: the piles an opponent chooses are read now, the rest stays open
def test_an_uncounted_part_of_a_look_opens_its_line(name: str, word: str) -> None:
    assert word in _words(name)


# the cards it reads rightly stand
@pytest.mark.parametrize(
    ("name", "family"),
    [
        ("Choco, Seeker of Paradise", "draw"),
        ("Wakanda Forever!", "mill"),
    ],
)
# invariant: a pile that is read now left the list; the others' cards stand
def test_what_the_look_reads_stands(name: str, family: str) -> None:
    assert _figures(name, family)
    assert _words(name)


# the draw's pile stands, and the pile not taken is the mill's
@pytest.mark.parametrize(
    "name", ["Atris, Oracle of Half-Truths", "Sauron's Ransom", "Riddles in the Dark"]
)
def test_the_pile_not_taken_is_milled(name: str) -> None:
    assert _figures(name, "draw")
    assert _figures(name, "mill")
    assert op.PILE_REST not in _words(name)


# invariant: piles of cards already in graveyards are no cards of your library
def test_piles_of_the_graveyards_cards_open_nothing() -> None:
    assert op.PILE_REST not in _words("Boneyard Parley")


# a range on a parked choice among cards is no variable number of targets; a parked
# clause that does target keeps its own
@pytest.mark.parametrize(
    ("name", "variable"),
    [("Reap Intellect", False), ("Worldpurge", False), ("Impact Resonance", True)],
)
def test_a_parked_choices_range_is_no_target(name: str, *, variable: bool) -> None:
    keys = {(s.key, s.subject) for s in test_signals(name)}
    assert (("per_target_payoff", "variable") in keys) is variable


# "in your opponents' graveyards": phase types the owner, so the return is no refill
# of yours
def test_a_return_of_the_opponents_dead_is_no_mass_recursion() -> None:
    found = {(s.key, s.subject) for s in test_signals("Supper for Spiders")}
    assert ("creature_recursion", "mass") not in found
    assert ("creature_recursion", "battlefield") in found


def _condition_of_a_search(name: str) -> tuple[object, object]:
    """``name``'s unit that searches, and its "if you search your library this way"."""
    for tree in trees_for(test_card(name)):
        for unit in tree.units:
            for node in iter_typed_nodes(unit.node):
                if tag_of(node) == "ScopedPlayerMatches":
                    return unit.node, node
    raise AssertionError(name)


# invariant: a search that always looks through your library is no condition; one that
# may leave the library out (Arachnus Spinner) stays one
@pytest.mark.parametrize(
    ("name", "made"), [("Claim Jumper", True), ("Arachnus Spinner", False)]
)
def test_a_search_of_two_places_stays_a_condition(name: str, *, made: bool) -> None:
    assert _own_search_made(*_condition_of_a_search(name)) is made


# invariant: nor is a search of another player's library yours (no card holds both the
# condition and such a search today: From the Ashes' search beside a real condition)
def test_a_search_of_another_players_library_stays_a_condition() -> None:
    _, condition = _condition_of_a_search("Claim Jumper")
    (tree,) = trees_for(test_card("From the Ashes"))
    assert not _own_search_made(tree.units[0].node, condition)


# invariant: a row for one card alone opens that card's other cost and no other's
def test_an_opened_cost_is_its_own_cards(monkeypatch) -> None:
    option = {"type": "AlternativeCost"}
    row = {"only": "Fictional Rhino"}
    monkeypatch.setattr(ol, "open_rows", lambda: {ol.reading(option): row})
    assert ol.open_cast({"name": "Fictional Rhino"}, option)
    assert not ol.open_cast({"name": "Fictional Ox"}, option)


# rows the second review found nothing to hold
# invariant: rows still open; one left the list as its line is read now
@pytest.mark.parametrize(
    ("name", "word", "family"),
    [
        ("Welcome the Darkness", "your life total becomes X is held as 0", "life"),
        ("Managorger Phoenix", "the five flame counters that bring it back", "enters"),
    ],
)
def test_an_open_row_holds_its_number_back(name: str, word: str, family: str) -> None:
    assert any(word in said for said in _words(name))
    assert not _figures(name, family)
